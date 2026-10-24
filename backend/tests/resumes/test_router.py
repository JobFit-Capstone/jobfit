from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from models.profiles import Profile
from models.resume import Resume
from models.resume_sections import ResumeSections
from repositories.profile_repository import profile_repository
from repositories.resume_repository import resume_repository
from repositories.resume_sections_repository import resume_sections_repository
from routers.resume_router import router

URL = "/api/resumes/upload"
PROFILE_ID = uuid4()


class FakeProfileRepository:
    async def get_profile(self, profile_id: UUID) -> Profile | None:
        return Profile(id=profile_id) if profile_id == PROFILE_ID else None


class FakeResumeRepository:
    def __init__(self):
        self.resumes: list[Resume] = []

    async def insert_resume(self, resume: Resume) -> Resume:
        resume.id = uuid4()
        self.resumes.append(resume)
        return resume


class FakeResumeSectionsRepository:
    def __init__(self):
        self.resume_sections: list[ResumeSections] = []

    async def insert_resume_sections(
        self, resume_sections: list[ResumeSections]
    ) -> list[ResumeSections]:
        self.resume_sections.extend(resume_sections)
        return resume_sections


@pytest.fixture
def resume_repo() -> FakeResumeRepository:
    return FakeResumeRepository()


@pytest.fixture
def sections_repo() -> FakeResumeSectionsRepository:
    return FakeResumeSectionsRepository()


@pytest.fixture
def app(resume_repo, sections_repo) -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(router)
    test_app.dependency_overrides[get_current_profile_id] = lambda: PROFILE_ID
    test_app.dependency_overrides[profile_repository] = FakeProfileRepository
    test_app.dependency_overrides[resume_repository] = lambda: resume_repo
    test_app.dependency_overrides[resume_sections_repository] = lambda: sections_repo
    return test_app


@pytest.fixture
def upload(app):
    client = TestClient(app)

    def _upload(
        content: bytes, content_type: str = "application/pdf", name: str = "resume.pdf"
    ):
        return client.post(URL, files={"file": (name, content, content_type)})

    return _upload


def test_upload_returns_structured_resume(upload, sample_pdf):
    response = upload(sample_pdf)
    assert response.status_code == 200
    body = response.json()
    assert body["filename"] == "resume.pdf"
    parsed_resume = body["parsed_resume"]
    assert {"education", "skills", "projects"} <= set(parsed_resume["sections"])
    assert "Python" in parsed_resume["skills"]["Languages"]
    assert len(parsed_resume["projects"]) == 2


def test_upload_persists_resume_and_sections(
    upload, sample_pdf, resume_repo, sections_repo
):
    body = upload(sample_pdf).json()

    [resume] = resume_repo.resumes
    assert body["resume_id"] == str(resume.id)
    assert resume.user_id == PROFILE_ID
    assert resume.file_name == "resume.pdf"
    assert resume.raw_text == body["parsed_resume"]["text"]

    stored = sections_repo.resume_sections
    assert [section.section_type for section in stored] == list(
        body["parsed_resume"]["sections"]
    )
    assert [section.sort_order for section in stored] == list(range(len(stored)))
    assert all(section.resume_id == resume.id for section in stored)
    skills = next(section for section in stored if section.section_type == "skills")
    assert skills.content.startswith("Languages: Python")


def test_unknown_profile_returns_404(app, upload, sample_pdf, resume_repo):
    app.dependency_overrides[get_current_profile_id] = uuid4
    assert upload(sample_pdf).status_code == 404
    assert resume_repo.resumes == []


def test_missing_token_rejected(app, upload, sample_pdf):
    del app.dependency_overrides[get_current_profile_id]
    assert upload(sample_pdf).status_code == 401


def test_non_pdf_content_type_rejected(upload):
    assert upload(b"hello", "text/plain", "resume.txt").status_code == 400


def test_spoofed_pdf_rejected(upload):
    assert upload(b"not really a pdf").status_code == 400


def test_blank_pdf_returns_422(upload, make_pdf, resume_repo):
    response = upload(make_pdf(None))
    assert response.status_code == 422
    assert "No extractable text" in response.json()["detail"]
    assert resume_repo.resumes == []


def test_oversized_file_returns_413(upload):
    response = upload(b"%PDF-" + b"0" * (5 * 1024 * 1024 + 1))
    assert response.status_code == 413
