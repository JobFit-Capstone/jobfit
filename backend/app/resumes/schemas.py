from pydantic import BaseModel


class ResumeUploadResponse(BaseModel):
    message: str
    filename: str
    size: int
