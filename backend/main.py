from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config.settings import settings
from routers.resume_router import router as resumes_router
from routers.job_router import router as jobs_router

app = FastAPI(
    title="JobFit API",
    description="Resume analysis and job matching",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(resumes_router)
app.include_router(jobs_router)


@app.get("/")
def root():
    return {"message": "JobFit API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
