"""Bound the complete upload body before multipart can write temporary files."""

import asyncio

from fastapi import HTTPException, Request
from starlette.datastructures import UploadFile
from starlette.responses import JSONResponse

MAX_BODY_BYTES = 5 * 1024 * 1024
UPLOAD_TIMEOUT_SECONDS = 15


def pdf_upload_openapi(*, required: bool) -> dict:
    # Documentation only: adding a File dependency would parse before auth.
    schema = {
        "type": "object",
        "properties": {"file": {"type": "string", "format": "binary"}},
    }
    if required:
        schema["required"] = ["file"]
    return {"requestBody": {
        "required": required,
        "description": "PDF upload; the complete multipart body must fit within 5 MiB.",
        "content": {"multipart/form-data": {"schema": schema}},
    }}


class UploadBoundaryMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        parts = scope.get("path", "").strip("/").split("/")
        upload = parts == ["api", "resumes", "upload"] or (
            len(parts) == 4 and parts[:2] == ["api", "resumes"] and parts[-1] in {"editor", "pdf"}
        )
        if scope["type"] != "http" or scope["method"] != "POST" or not upload:
            return await self.app(scope, receive, send)
        lengths = [v for k, v in scope["headers"] if k.lower() == b"content-length"]
        if lengths:
            try:
                if len(lengths) != 1 or not lengths[0].isdigit():
                    raise ValueError
                size = int(lengths[0])
            except ValueError:
                return await JSONResponse({"detail": "Invalid Content-Length."}, 400)(scope, receive, send)
            if size > MAX_BODY_BYTES:
                return await JSONResponse({"detail": "Upload body exceeds the 5 MiB limit."}, 413)(scope, receive, send)

        buffered = False

        async def collect():
            body = bytearray()
            while True:
                message = await receive()
                if message["type"] == "http.disconnect":
                    raise HTTPException(400, "Upload disconnected.")
                chunk = message.get("body", b"")
                if len(body) + len(chunk) > MAX_BODY_BYTES:
                    raise HTTPException(413, "Upload body exceeds the 5 MiB limit.")
                body.extend(chunk)
                if not message.get("more_body", False):
                    return {"type": "http.request", "body": bytes(body), "more_body": False}

        async def bounded_receive():
            nonlocal buffered
            if buffered:
                return await receive()
            buffered = True
            try:
                return await asyncio.wait_for(collect(), UPLOAD_TIMEOUT_SECONDS)
            except TimeoutError:
                raise HTTPException(408, "Upload timed out.") from None

        # The endpoints declare Request rather than File, so auth dependencies
        # finish before the first receive. No body reaches multipart until its
        # entire size has been verified, including chunked or lying clients.
        await self.app(scope, bounded_receive, send)


async def pdf_upload(request: Request, *, required: bool) -> UploadFile | None:
    form = await request.form(max_files=1, max_fields=0)
    file = form.get("file")
    if file is None and not required:
        await form.close()
        return None
    if not isinstance(file, UploadFile):
        await form.close()
        raise HTTPException(422, "A PDF file is required.")
    # Manual form parsing does not get FastAPI's automatic UploadFile cleanup.
    # The routers read the bounded file and close it in a finally block.
    return file
