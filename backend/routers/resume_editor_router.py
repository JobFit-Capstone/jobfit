from uuid import UUID

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import StreamingResponse

from auth.dependencies import get_current_profile_id
from dtos.resume_editor_dtos import (
    EditorChatRequest,
    EditorDocumentResponse,
    EditorRenderRequest,
)
from services.resume_editor_service import ResumeEditorService, resume_editor_service
from services.ai_limits import ChatStreamingResponse, acquire_chat_slot, release_chat_slot
from services.resume_service import MAX_UPLOAD_BYTES
from libraries.uploads import pdf_upload_openapi

router = APIRouter(prefix="/api/resumes/{resume_id}/editor", tags=["resume editor"])


@router.post("", response_model=EditorDocumentResponse, openapi_extra=pdf_upload_openapi(required=False))
async def open_editor(
    resume_id: UUID,
    # The original PDF from Storage, when the client has it. Its layout gives
    # better structure than the text saved at upload.
    request: Request,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeEditorService = Depends(resume_editor_service),
) -> EditorDocumentResponse:
    from libraries.uploads import pdf_upload

    file = await pdf_upload(request, required=False)
    # Authentication dependencies have completed before multipart parsing.
    try:
        contents = await file.read(MAX_UPLOAD_BYTES + 1) if file is not None else None
    finally:
        if file is not None:
            await file.close()
    return await service.load_document(profile_id, resume_id, contents)


@router.post("/pdf", response_class=Response)
async def render_editor_pdf(
    resume_id: UUID,
    body: EditorRenderRequest,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeEditorService = Depends(resume_editor_service),
) -> Response:
    pdf = await service.render_pdf(profile_id, resume_id, body.document, single_page=body.single_page)
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Cache-Control": "no-store"},
    )


@router.post("/chat", response_class=StreamingResponse)
async def chat_with_editor(
    resume_id: UUID,
    body: EditorChatRequest,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeEditorService = Depends(resume_editor_service),
) -> StreamingResponse:
    acquire_chat_slot(profile_id)
    try:
        events = await service.chat(profile_id, resume_id, body)
        return ChatStreamingResponse(events, profile_id)
    except BaseException:
        release_chat_slot(profile_id)
        raise
