from fastapi import FastAPI

from routers.resume_editor_router import router as editor_router
from routers.resume_router import router as resume_router


def test_upload_openapi_restores_multipart_without_changing_auth_dependencies():
    app = FastAPI()
    app.include_router(resume_router)
    app.include_router(editor_router)
    paths = app.openapi()["paths"]
    for path, required in (("/api/resumes/upload", True), ("/api/resumes/{resume_id}/pdf", True),
                           ("/api/resumes/{resume_id}/editor", False)):
        operation = paths[path]["post"]
        body = operation["requestBody"]
        assert body["required"] is required
        schema = body["content"]["multipart/form-data"]["schema"]
        assert schema["properties"]["file"] == {"type": "string", "format": "binary"}
        assert ("file" in schema.get("required", [])) is required
        assert "5 MiB" in body["description"]
        assert operation["security"] == [{"HTTPBearer": []}]
