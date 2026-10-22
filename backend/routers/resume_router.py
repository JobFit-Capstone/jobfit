from uuid import UUID

from auth.dependencies import get_current_profile_id

from dtos.resume_dtos import ResumeUploadResponse

from services.resume_service import (
    MAX_UPLOAD_BYTES,
    ResumeService,
    resume_service
)

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends, status

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

@router.post("/upload", response_model=ResumeUploadResponse, status_code=status.HTTP_200_OK)
async def upload_resume(
    file: UploadFile = File(...),
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeService = Depends(resume_service)
    ) -> ResumeUploadResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted."
        )

    # Read at most one byte over the limit so oversized uploads can be rejected
    # without loading the entire file into memory. The service returns the 413.
    contents = await file.read(MAX_UPLOAD_BYTES + 1)

    return await service.upload_resume(profile_id, file.filename, contents)
