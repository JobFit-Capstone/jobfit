from fastapi import FastAPI

app = FastAPI(
    title="JobFit API",
    description="Resume analysis and job matching",
    version="0.1.0",
)


@app.get("/")
def root():
    return {"message": "JobFit API is running"}


@app.get("/health")
def health_check():
    return {"status": "healthy"}
