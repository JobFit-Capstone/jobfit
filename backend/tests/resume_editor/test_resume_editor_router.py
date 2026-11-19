import json
from types import SimpleNamespace
from uuid import uuid4

import pymupdf
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from libraries.resumes.document_render import render_pdf
from repositories.resume_repository import function_scoped_resume_repository
from repositories.target_job_repository import target_job_repository
from routers.resume_editor_router import router
from services.resume_edit_agent import resume_edit_agent

PROFILE_ID = uuid4()
RESUME_ID = uuid4()
JOB_ID = uuid4()


class FakeResumeRepository:
    def __init__(self, raw_text: str):
        self.raw_text = raw_text

    async def get_resume(self, resume_id, user_id):
        if (resume_id, user_id) != (RESUME_ID, PROFILE_ID):
            return None
        return SimpleNamespace(id=RESUME_ID, file_name="jane.pdf", raw_text=self.raw_text)


class FakeJobRepository:
    def __init__(self):
        self.calls = []

    async def get_jobs(self, job_ids, user_id):
        self.calls.append((job_ids, user_id))
        return [
            SimpleNamespace(id=JOB_ID, title="Backend Engineer", company_name="Acme",
                            location="Remote", description="Python and PostgreSQL.")
        ] if JOB_ID in job_ids else []


class FakeAgent:
    def __init__(self, configured=True):
        self.configured = configured
        self.calls = []

    async def run(self, document, message, history, jobs):
        self.calls.append((document, message, history, jobs))
        yield {"type": "text", "text": "Done ✓"}
        yield {"type": "done", "document": document.model_dump(), "reply": "Done ✓"}


@pytest.fixture
def setup(sample_text):
    agent = FakeAgent()
    jobs = FakeJobRepository()
    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[get_current_profile_id] = lambda: PROFILE_ID
    app.dependency_overrides[function_scoped_resume_repository] = lambda: FakeResumeRepository(sample_text)
    app.dependency_overrides[target_job_repository] = lambda: jobs
    app.dependency_overrides[resume_edit_agent] = lambda: agent
    return SimpleNamespace(app=app, client=TestClient(app), agent=agent, jobs=jobs)


def url(path: str = "", resume_id=RESUME_ID) -> str:
    return f"/api/resumes/{resume_id}/editor{path}"


def test_open_editor_uses_the_uploaded_pdf_layout(setup, sample_document):
    pdf = render_pdf(sample_document)

    response = setup.client.post(url(), files={"file": ("jane.pdf", pdf, "application/pdf")})

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "pdf" and body["filename"] == "jane.pdf"
    assert body["source_page_count"] == 1
    assert body["document"] == sample_document.model_dump()
    assert body["ai_enabled"] is True


def test_open_editor_reports_when_ai_is_not_configured(setup):
    setup.agent.configured = False
    response = setup.client.post(url())
    assert response.status_code == 200
    assert response.json()["ai_enabled"] is False


def test_open_editor_without_a_pdf_falls_back_to_saved_text(setup):
    response = setup.client.post(url())

    assert response.status_code == 200
    body = response.json()
    assert body["source"] == "text"
    assert body["source_page_count"] is None
    assert body["document"]["blocks"][0] == {"id": "b1", "kind": "name", "text": "Jane Doe", "meta": ""}


def test_open_editor_falls_back_to_text_when_the_pdf_is_unreadable(setup):
    response = setup.client.post(url(), files={"file": ("x.pdf", b"%PDF-1.7 broken", "application/pdf")})

    assert response.status_code == 200
    assert response.json()["source"] == "text"


def test_open_editor_for_another_users_resume_is_404(setup):
    assert setup.client.post(url(resume_id=uuid4())).status_code == 404


@pytest.mark.parametrize("path", ["", "/pdf", "/chat"])
def test_other_account_cannot_open_render_or_edit_known_resume(setup, sample_document, path):
    setup.app.dependency_overrides[get_current_profile_id] = uuid4
    body = {"document": sample_document.model_dump(), "message": "Edit this"}
    response = setup.client.post(url(path), json=body) if path else setup.client.post(url())
    assert response.status_code == 404
    assert response.json()["detail"] == "Resume not found"
    assert setup.agent.calls == []
    assert setup.jobs.calls == []


def test_requests_require_authentication(setup):
    del setup.app.dependency_overrides[get_current_profile_id]
    assert setup.client.post(url()).status_code == 401


def test_render_returns_a_pdf(setup, sample_document):
    response = setup.client.post(url("/pdf"), json={"document": sample_document.model_dump()})

    assert response.status_code == 200
    assert response.headers["content-type"] == "application/pdf"
    with pymupdf.open(stream=response.content, filetype="pdf") as doc:
        assert "Jane Doe" in doc[0].get_text()


def test_render_rejects_an_empty_document(setup):
    assert setup.client.post(url("/pdf"), json={"document": {"blocks": []}}).status_code == 422


def test_single_page_export_compacts_without_dropping_bullets(setup):
    blocks = [
        {"id": f"b{i}", "kind": "bullet",
         "text": f"Example bullet {i}: Built and maintained reporting tools for the operations team."}
        for i in range(55)
    ]
    body = {"document": {"blocks": blocks}}

    default = setup.client.post(url("/pdf"), json=body)
    with pymupdf.open(stream=default.content, filetype="pdf") as pdf:
        assert pdf.page_count == 2

    fit = setup.client.post(url("/pdf"), json={**body, "single_page": True})
    assert fit.status_code == 200
    with pymupdf.open(stream=fit.content, filetype="pdf") as pdf:
        assert pdf.page_count == 1
        text = pdf[0].get_text()
        assert all(block["text"] in text for block in blocks)


def test_single_page_export_reports_overflow(setup):
    blocks = [
        {"id": f"b{i}", "kind": "bullet", "text": "Built and maintained tools for the operations team."}
        for i in range(100)
    ]
    response = setup.client.post(url("/pdf"), json={"document": {"blocks": blocks}, "single_page": True})
    assert response.status_code == 422
    assert "does not fit on one page" in response.json()["detail"]


def chat_body(document, **extra):
    return {"document": document.model_dump(), "message": "Tailor it", **extra}


def test_chat_streams_server_sent_events(setup, sample_document):
    response = setup.client.post(url("/chat"), json=chat_body(
        sample_document, job_ids=[str(JOB_ID)],
        history=[{"role": "user", "content": "Hi"}, {"role": "assistant", "content": "Hello"}],
    ))

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/event-stream")
    events = [json.loads(chunk.removeprefix("data: ")) for chunk in response.text.strip().split("\n\n")]
    assert [event["type"] for event in events] == ["text", "done"]
    assert events[0]["text"] == "Done ✓"

    [(document, message, history, jobs)] = setup.agent.calls
    assert message == "Tailor it" and [turn.role for turn in history] == ["user", "assistant"]
    assert [(job.title, job.company) for job in jobs] == [("Backend Engineer", "Acme")]
    assert setup.jobs.calls == [([JOB_ID], PROFILE_ID)]


def test_chat_with_an_unknown_job_is_404(setup, sample_document):
    response = setup.client.post(url("/chat"), json=chat_body(sample_document, job_ids=[str(uuid4())]))
    assert response.status_code == 404
    assert setup.agent.calls == []


def test_chat_without_an_api_key_is_503(setup, sample_document):
    setup.agent.configured = False
    response = setup.client.post(url("/chat"), json=chat_body(sample_document))
    assert response.status_code == 503
    assert "not configured" in response.json()["detail"]


@pytest.mark.parametrize("change", [
    {"message": "   "},
    {"job_ids": [str(uuid4()) for _ in range(4)]},
])
def test_chat_validates_the_request(setup, sample_document, change):
    response = setup.client.post(url("/chat"), json={**chat_body(sample_document), **change})
    assert response.status_code == 422


def test_chat_rejects_a_document_with_an_invalid_block_kind(setup, sample_document):
    body = chat_body(sample_document)
    body["document"]["blocks"][0]["kind"] = "heading"
    assert setup.client.post(url("/chat"), json=body).status_code == 422
