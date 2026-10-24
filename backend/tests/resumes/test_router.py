from fastapi import FastAPI
from fastapi.testclient import TestClient

from routers.resume_router import router

app = FastAPI()
app.include_router(router)
client = TestClient(app)

URL = "/api/resumes/upload"


def upload(
    content: bytes, content_type: str = "application/pdf", name: str = "resume.pdf"
):
    return client.post(URL, files={"file": (name, content, content_type)})


def test_upload_returns_structured_resume(sample_pdf):
    res = upload(sample_pdf)
    assert res.status_code == 200
    body = res.json()
    assert body["filename"] == "resume.pdf"
    parsed_resume = body["parsed_resume"]
    assert {"education", "skills", "projects"} <= set(parsed_resume["sections"])
    assert "Python" in parsed_resume["skills"]["Languages"]
    assert len(parsed_resume["projects"]) == 2


def test_non_pdf_content_type_rejected():
    assert upload(b"hello", "text/plain", "resume.txt").status_code == 400


def test_spoofed_pdf_rejected():
    assert upload(b"not really a pdf").status_code == 400


def test_blank_pdf_returns_422(make_pdf):
    res = upload(make_pdf(None))
    assert res.status_code == 422
    assert "No extractable text" in res.json()["detail"]


def test_oversized_file_returns_413():
    res = upload(b"%PDF-" + b"0" * (5 * 1024 * 1024 + 1))
    assert res.status_code == 413
