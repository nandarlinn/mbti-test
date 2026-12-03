import pytest

pytest.importorskip("fastapi")
pytest.importorskip("httpx")

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app, calculator  # noqa: E402

client = TestClient(app)


def test_questions():
    r = client.get("/api/questions")
    assert r.status_code == 200
    body = r.json()
    assert body["count"] == 88 == len(body["questions"])
    assert set(body["questions"][0]) == {"id", "statement"}


def test_incomplete_answers_rejected():
    r = client.post("/api/result", json={"answers": {"1": 2}})
    assert r.status_code == 422


def test_bad_value_rejected():
    ans = {q["id"]: 0 for q in calculator.questions}
    ans[1] = 3
    assert client.post("/api/result", json={"answers": ans}).status_code == 422


def test_valid_result():
    ans = {q["id"]: 1 for q in calculator.questions}
    r = client.post("/api/result", json={"answers": ans})
    assert r.status_code == 200
    body = r.json()
    assert len(body["type"]) == 4
    assert body["profile"]["title"]
    assert body["trace"]


def test_index_served():
    r = client.get("/")
    assert r.status_code == 200 and "MBTI" in r.text
