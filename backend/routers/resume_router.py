from uuid import UUID

from auth.dependencies import get_current_profile_id
from dtos.resume_dtos import ResumeListResponse, ResumeUploadResponse
from fastapi import APIRouter, Depends, HTTPException, Response, Request, status
from services.resume_service import MAX_UPLOAD_BYTES, ResumeService, resume_service
from services.resume_deletion_service import ResumeDeletionService, resume_deletion_service
from services.resume_selection_service import ResumeSelectionService, resume_selection_service
from libraries.uploads import pdf_upload_openapi
from services.resume_pdf_service import ResumePdfService, resume_pdf_service

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.get("", response_model=ResumeListResponse)
async def list_resumes(
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeSelectionService = Depends(resume_selection_service),
) -> ResumeListResponse:
    return await service.list_resumes(profile_id)


@router.put("/{resume_id}/active", status_code=status.HTTP_204_NO_CONTENT)
async def set_active_resume(
    resume_id: UUID,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeSelectionService = Depends(resume_selection_service),
) -> Response:
    await service.set_active_resume(resume_id, profile_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_200_OK,
    openapi_extra=pdf_upload_openapi(required=True),
)
async def upload_resume(
    request: Request,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeService = Depends(resume_service),
) -> ResumeUploadResponse:
    from libraries.uploads import pdf_upload

    file = await pdf_upload(request, required=True)
    try:
        return await _upload_file(file, profile_id, service)
    finally:
        await file.close()


async def _upload_file(file, profile_id, service):
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted.",
        )

    # Read at most one byte over the limit so oversized uploads can be rejected
    # without loading the entire file into memory. The service returns the 413.
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    return await service.upload_resume(profile_id, file.filename, contents)


@router.post("/{resume_id}/pdf", status_code=204, openapi_extra=pdf_upload_openapi(required=True))
async def store_resume_pdf(
    resume_id: UUID,
    request: Request,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumePdfService = Depends(resume_pdf_service, scope="function"),
) -> Response:
    from libraries.uploads import pdf_upload

    file = await pdf_upload(request, required=True)
    try:
        if file.content_type != "application/pdf":
            raise HTTPException(400, "Only PDF files are accepted.")
        contents = await file.read(MAX_UPLOAD_BYTES + 1)
    finally:
        await file.close()
    await service.store(resume_id, profile_id, contents)
    return Response(status_code=204)


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: UUID,
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeDeletionService = Depends(resume_deletion_service, scope="function"),
) -> Response:
    # A retry after a lost response or a concurrent delete is safe.
    await service.delete(resume_id, profile_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
