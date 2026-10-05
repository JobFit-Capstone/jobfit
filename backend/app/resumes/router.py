from fastapi import APIRouter, File, HTTPException, UploadFile

router = APIRouter(prefix="/api/resumes", tags=["resumes"])


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):
    if file.content_type != "application/pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are accepted.")

    contents = await file.read()

    return {
        "message": "Resume uploaded successfully",
        "filename": file.filename,
        "size": len(contents),
    }
