from uuid import UUID

from auth.dependencies import get_current_profile_id
from dtos.resume_dtos import ParsedResume, ResumeListItem, ResumeListResponse, ResumeUploadResponse
from fastapi import APIRouter, Depends, File, HTTPException, Response, UploadFile, status
from libraries.resumes.serialization import resume_jsonl
from libraries.resumes.sections import parse_projects, parse_skills
from repositories.resume_repository import ResumeRepository, resume_repository
from services.resume_service import MAX_UPLOAD_BYTES, ResumeService, resume_service

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.get("", response_model=ResumeListResponse)
async def list_resumes(
    profile_id: UUID = Depends(get_current_profile_id),
    repository: ResumeRepository = Depends(resume_repository),
) -> ResumeListResponse:
    resumes = await repository.get_resumes_by_user(profile_id)
    return ResumeListResponse(items=[
        ResumeListItem(
            resume_id=resume.id,
            filename=resume.file_name,
            created_at=resume.created_at,
        )
        for resume in resumes
    ])


@router.post(
    "/upload",
    response_model=ResumeUploadResponse,
    status_code=status.HTTP_200_OK,
)
async def upload_resume(
    file: UploadFile = File(...),
    profile_id: UUID = Depends(get_current_profile_id),
    service: ResumeService = Depends(resume_service),
) -> ResumeUploadResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF files are accepted.",
        )

    # Read at most one byte over the limit so oversized uploads can be rejected
    # without loading the entire file into memory. The service returns the 413.
    contents = await file.read(MAX_UPLOAD_BYTES + 1)
    return await service.upload_resume(profile_id, file.filename, contents)


@router.get("/{resume_id}/jsonl")
async def download_resume_jsonl(
    resume_id: UUID,
    profile_id: UUID = Depends(get_current_profile_id),
    repository: ResumeRepository = Depends(resume_repository),
) -> Response:
    resume = await repository.get_resume_with_sections(resume_id, profile_id)
    if resume is None:
        raise HTTPException(404, "Resume not found")
    sections = {
        section.section_type: section.content.splitlines()
        for section in resume.resume_sections
    }
    parsed = ParsedResume(
        text=resume.raw_text, sections=sections,
        skills=parse_skills(sections.get("skills", [])),
        projects=parse_projects(sections.get("projects", [])),
        education=sections.get("education", []),
        experience=sections.get("experience", []),
    )
    return Response(
        content=resume_jsonl(resume.id, resume.file_name, parsed),
        media_type="application/x-ndjson",
        headers={
            "Content-Disposition": f'attachment; filename="resume-{resume.id}.jsonl"',
            "Cache-Control": "no-store",
        },
    )


@router.delete("/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_resume(
    resume_id: UUID,
    profile_id: UUID = Depends(get_current_profile_id),
    repository: ResumeRepository = Depends(resume_repository, scope="function"),
) -> Response:
    # A retry after a lost response or a concurrent delete is safe.
    await repository.delete_resume(resume_id, profile_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
