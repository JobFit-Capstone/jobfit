from unittest.mock import AsyncMock
from uuid import UUID, uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from models.profiles import Profile
from models.resume import Resume
from models.resume_sections import ResumeSections
from models.resume_skill import ResumeSkill
from models.skill import Skill
from repositories.profile_repository import profile_repository
from repositories.resume_repository import resume_repository
from repositories.resume_sections_repository import resume_sections_repository
from repositories.resume_skills_repository import resume_skills_repository
from repositories.skills_repository import skill_repository
from routers.resume_router import router
from services.embedding_service import resume_embedding_service
from libraries.uploads import UploadBoundaryMiddleware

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


class FakeSkillRepository:
    def __init__(self):
        self.skills: dict[str, Skill] = {}

    async def get_or_create_skills(self, names: list[str]) -> list[Skill]:
        for name in names:
            self.skills.setdefault(name, Skill(id=len(self.skills) + 1, name=name))
        return [self.skills[name] for name in sorted(set(names))]


class FakeResumeSkillsRepository:
    def __init__(self):
        self.resume_skills: list[ResumeSkill] = []

    async def insert_resume_skills(
        self, resume_id: UUID, skill_ids: list[int]
    ) -> list[ResumeSkill]:
        inserted = [
            ResumeSkill(resume_id=resume_id, skill_id=skill_id) for skill_id in skill_ids
        ]
        self.resume_skills.extend(inserted)
        return inserted


@pytest.fixture
def resume_repo() -> FakeResumeRepository:
    return FakeResumeRepository()


@pytest.fixture
def sections_repo() -> FakeResumeSectionsRepository:
    return FakeResumeSectionsRepository()


@pytest.fixture
def skill_repo() -> FakeSkillRepository:
    return FakeSkillRepository()


@pytest.fixture
def resume_skills_repo() -> FakeResumeSkillsRepository:
    return FakeResumeSkillsRepository()


@pytest.fixture
def embedding_service():
    return AsyncMock(embed_resume=AsyncMock(return_value=True))


@pytest.fixture
def app(resume_repo, sections_repo, skill_repo, resume_skills_repo, embedding_service) -> FastAPI:
    test_app = FastAPI()
    test_app.add_middleware(UploadBoundaryMiddleware)
    test_app.include_router(router)
    test_app.dependency_overrides[get_current_profile_id] = lambda: PROFILE_ID
    test_app.dependency_overrides[profile_repository] = FakeProfileRepository
    test_app.dependency_overrides[resume_repository] = lambda: resume_repo
    test_app.dependency_overrides[resume_sections_repository] = lambda: sections_repo
    test_app.dependency_overrides[skill_repository] = lambda: skill_repo
    test_app.dependency_overrides[resume_skills_repository] = lambda: resume_skills_repo
    test_app.dependency_overrides[resume_embedding_service] = lambda: embedding_service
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
    assert body["feedback"]["strengths"]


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


def test_upload_links_resume_to_skills(
    upload, sample_pdf, resume_repo, skill_repo, resume_skills_repo
):
    body = upload(sample_pdf).json()

    [resume] = resume_repo.resumes
    expected = {
        name for names in body["parsed_resume"]["skills"].values() for name in names
    }
    # Category labels like "Languages" are not skills themselves
    assert set(skill_repo.skills) == expected
    linked = {link.skill_id for link in resume_skills_repo.resume_skills}
    assert linked == {skill.id for skill in skill_repo.skills.values()}
    assert all(link.resume_id == resume.id for link in resume_skills_repo.resume_skills)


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


def test_upload_requests_embedding(upload, sample_pdf, embedding_service):
    response = upload(sample_pdf)
    assert response.status_code == 200
    body = response.json()
    embedding_service.embed_resume.assert_awaited_once_with(
        UUID(body["resume_id"]), body["parsed_resume"]["sections"]
    )


def test_upload_can_retry_after_embedding_failure(upload, sample_pdf, embedding_service):
    from fastapi import HTTPException

    embedding_service.embed_resume.side_effect = [
        HTTPException(status_code=503, detail="Resume embedding is temporarily unavailable. Please retry."),
        True,
    ]
    assert upload(sample_pdf).status_code == 503
    assert upload(sample_pdf).status_code == 200


def test_unauthenticated_upload_never_parses_or_spools(app, monkeypatch):
    from starlette.formparsers import MultiPartParser

    del app.dependency_overrides[get_current_profile_id]
    def unexpected(*args, **kwargs):
        raise AssertionError("Multipart must not be parsed")
    monkeypatch.setattr(MultiPartParser, "parse", unexpected)
    client = TestClient(app)
    assert client.post(URL, content=b"", headers={"Content-Length": str(6 * 1024 * 1024)}).status_code == 413
    assert client.post(URL, content=iter([b"x" * (6 * 1024 * 1024)]),
                       headers={"Content-Type": "multipart/form-data; boundary=test"}).status_code == 401


@pytest.mark.parametrize("declared_length", [None, "1"])
def test_streamed_oversize_upload_never_reaches_multipart_data(app, monkeypatch, declared_length):
    from starlette.formparsers import MultiPartParser

    def unexpected(*args):
        raise AssertionError("Oversize bytes reached multipart")
    monkeypatch.setattr(MultiPartParser, "on_part_data", unexpected)
    headers = {"Content-Type": "multipart/form-data; boundary=test"}
    if declared_length:
        headers["Content-Length"] = declared_length
    response = TestClient(app).post(URL, content=iter([b"x" * (6 * 1024 * 1024)]), headers=headers)
    assert response.status_code == 413


def test_parse_timeout_returns_clean_422(upload, sample_pdf, monkeypatch, resume_repo):
    from libraries.resumes.pdf_worker import PDFTimeoutError
    def timed_out(*args):
        raise PDFTimeoutError("PDF processing timed out.")
    monkeypatch.setattr("services.resume_service.run_pdf_task", timed_out)
    response = upload(sample_pdf)
    assert response.status_code == 422
    assert response.json()["detail"] == "PDF processing timed out."
    assert resume_repo.resumes == []


def test_resume_creation_commit_completes_before_success_is_sent(app, sample_pdf, monkeypatch):
    from database.session import get_db
    from repositories.resume_repository import ResumeRepository
    db = AsyncMock()
    db.commit.side_effect = RuntimeError("synthetic commit failure")
    async def session():
        try:
            yield db
            await db.commit()
        except Exception:
            await db.rollback()
            raise
    async def insert(self, resume):
        resume.id = uuid4()
        return resume
    app.dependency_overrides.pop(resume_repository)
    app.dependency_overrides[get_db] = session
    monkeypatch.setattr(ResumeRepository, "insert_resume", insert)
    sent = []
    async def observed(scope, receive, send):
        async def observe(message):
            if message["type"] == "http.response.start":
                sent.append(message["status"])
            await send(message)
        await app(scope, receive, observe)
    with pytest.raises(RuntimeError, match="synthetic commit failure"):
        TestClient(observed).post(URL, files={"file": ("resume.pdf", sample_pdf, "application/pdf")})
    assert sent == [500]
    db.rollback.assert_awaited_once()
