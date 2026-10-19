from libraries.resumes import parser

from dtos.resume_dtos import (
  ParsedResume,
  ResumeUploadResponse
)

from services.resume_service import (
    ResumeService,
    resume_service
)

from fastapi import APIRouter, File, HTTPException, UploadFile, Depends
from fastapi.concurrency import run_in_threadpool

router = APIRouter(prefix="/api/resumes", tags=["resumes"])

@router.post("/upload", response_model=ResumeUploadResponse)
async def upload_resume(
    file: UploadFile = File(...),
    service: ResumeService = Depends(resume_service)
    ) -> ResumeUploadResponse:
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()

    try:
        # PyMuPDF is synchronous and CPU-bound, so run it off the event loop
        result = await run_in_threadpool(service.process_resume, contents)
    except service.InvalidUploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=str(exc))
    except parser.PDFParseError as exc:
        # covers encrypted, empty/scanned, too-long and corrupt PDFs
        raise HTTPException(status_code=422, detail=str(exc))

    return ResumeUploadResponse(
        filename=file.filename,
        page_count=result.page_count,
        word_count=result.word_count,
        parsed_resume=ParsedResume(
            text=result.text,
            sections=result.sections,
            skills=result.skills,
            projects=result.projects,
            education=result.education,
            experience=result.experience,
        ),
    )
