from app.api import resumes
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(
    title="JobFit API",
    description="Resume analysis and job matching",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resumes.router)


@app.get("/")
def root():
    return {"message": "JobFit API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
