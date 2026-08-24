"""Integration tests run against the Compose PostgreSQL service."""
import re,uuid
import pytest,pytest_asyncio
from httpx import ASGITransport,AsyncClient
from sqlalchemy import delete,select
from app import main
from app.main import app,engine,DB
from app.models import Base,Session,Message

@pytest_asyncio.fixture
async def api():
    # pytest-asyncio creates a fresh event loop per test. Dispose the shared
    # application pool so asyncpg never reuses a connection owned by a previous loop.
    await engine.dispose()
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    try:
        async with AsyncClient(transport=ASGITransport(app=app),base_url="http://test") as client:
            yield client
    finally:
        await engine.dispose()

@pytest.mark.asyncio
async def test_session_api_persists_metadata(api):
    response=await api.post("/api/sessions",json={"provider":"ollama","user_metadata":{"team":"evaluation"}})
    assert response.status_code==201
    session_id=uuid.UUID(response.json()["session_id"])
    async with DB() as db:
        row=await db.get(Session,session_id)
        assert row and row.metadata_json["provider"]=="ollama" and row.metadata_json["team"]=="evaluation"
        await db.delete(row);await db.commit()

@pytest.mark.asyncio
async def test_sessions_are_isolated_and_artifact_is_complete(api,monkeypatch):
    class Row:
        id=uuid.uuid4();episode_slug="growth-team";episode_title="How to build a high-performing growth team";guest="Adam Fishman";source_url="https://example.com/growth-team";chunk_index=0;chunk_text="A growth strategy needs a repeatable execution system, appropriate leadership competencies, time, and patience."
    async def fake_retrieve(db,query,top_k=5):return [(0.95,Row())]
    monkeypatch.setattr(main,"retrieve",fake_retrieve)
    ids=[]
    for label in ("alpha","beta"):
        created=await api.post("/api/sessions",json={"provider":"ollama","user_metadata":{"label":label}})
        session_id=created.json()["session_id"];ids.append(uuid.UUID(session_id))
        answer=await api.post(f"/api/sessions/{session_id}/messages",json={"message":"How can a leader build a high-performing growth team?","provider":"ollama"})
        assert answer.status_code==200 and answer.json()["sources"][0]["guest"]=="Adam Fishman"
    artifact=await api.post("/api/artifacts/generate",json={"session_id":str(ids[0]),"format":"markdown","instructions":"Ship 30 for 30 essay","provider":"ollama"})
    assert artifact.status_code==200
    assert 1100<=len(re.findall(r"\b\w+\b",artifact.json()["content"]))<=1400
    async with DB() as db:
        counts=[]
        for session_id in ids:
            counts.append(len((await db.execute(select(Message).where(Message.session_id==session_id))).scalars().all()))
        assert counts==[2,2]
        await db.execute(delete(Session).where(Session.id.in_(ids)));await db.commit()

@pytest.mark.asyncio
async def test_unknown_session_has_structured_error(api):
    response=await api.post(f"/api/sessions/{uuid.uuid4()}/messages",json={"message":"A valid question"})
    assert response.status_code==404
    assert response.json()["detail"]["code"]=="SESSION_NOT_FOUND"
