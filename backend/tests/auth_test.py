def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_health(client):
    assert client.get("/health").json() == {"status": "healthy"}


def test_me_without_token_rejected(client):
    r = client.get("/api/auth/me")
    assert r.status_code in (401, 403)  # varies by FastAPI version


def test_me_with_valid_token(client, make_token):
    r = client.get("/api/auth/me", headers=auth(make_token()))
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == "123e4567-e89b-12d3-a456-426614174000"
    assert body["email"] == "bryan@example.com"
    assert body["role"] == "authenticated"


def test_me_with_expired_token(client, make_token):
    r = client.get("/api/auth/me", headers=auth(make_token(exp=1)))
    assert r.status_code == 401


def test_me_with_wrong_audience(client, make_token):
    r = client.get("/api/auth/me", headers=auth(make_token(aud="something-else")))
    assert r.status_code == 401


def test_me_with_wrong_issuer(client, make_token):
    r = client.get(
        "/api/auth/me", headers=auth(make_token(iss="https://evil.example/auth/v1"))
    )
    assert r.status_code == 401


def test_me_with_garbage_token(client):
    r = client.get("/api/auth/me", headers=auth("not-a-jwt"))
    assert r.status_code == 401


def test_me_with_invalid_sub(client, make_token):
    r = client.get("/api/auth/me", headers=auth(make_token(sub="not-a-uuid")))
    assert r.status_code == 401
