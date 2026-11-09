import json
from types import SimpleNamespace
from uuid import uuid4

from fastapi import FastAPI
from fastapi.testclient import TestClient

from auth.dependencies import get_current_profile_id
from repositories.resume_repository import resume_repository
from routers.resume_router import router


def test_jsonl_is_generated_from_stored_data_for_the_owner():
    resume_id, user_id = uuid4(), uuid4()
    calls = []

    class Repository:
        async def get_resume_with_sections(self, requested_id, owner_id):
            calls.append((requested_id, owner_id))
            if requested_id != resume_id:
                return None
            return SimpleNamespace(
                id=resume_id, file_name='resume.pdf', raw_text='Python\nSQL',
                resume_sections=[SimpleNamespace(section_type='skills', content='Languages: Python, SQL')],
            )

    app = FastAPI()
    app.include_router(router)
    app.dependency_overrides[resume_repository] = Repository
    client = TestClient(app)
    assert client.get(f'/api/resumes/{resume_id}/jsonl').status_code == 401
    app.dependency_overrides[get_current_profile_id] = lambda: user_id
    response = client.get(f'/api/resumes/{resume_id}/jsonl')
    assert response.status_code == 200
    assert len(response.text.splitlines()) == 1
    record = json.loads(response.text)
    assert record['parsed_resume']['text'] == 'Python\nSQL'
    assert record['parsed_resume']['skills'] == {'Languages': ['Python', 'SQL']}
    assert record['resume_id'] == str(resume_id)
    assert calls == [(resume_id, user_id)]
    assert response.headers['cache-control'] == 'no-store'
    assert 'attachment;' in response.headers['content-disposition']
    assert client.get(f'/api/resumes/{uuid4()}/jsonl').status_code == 404
