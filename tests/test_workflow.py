from pathlib import Path

from fastapi.testclient import TestClient

from app.config import settings
from app.database import SessionLocal
from app.main import app
from app.models import Business
from app.routers import documents
from app.services import rag


def test_workspace_and_chat(monkeypatch):
    client = TestClient(app)
    credentials = {"email": "owner@example.org", "password": "test-password"}
    registration = client.post("/api/auth/register", json={
        **credentials, "password_confirm": credentials["password"], "business_name": "Shop",
    })
    assert registration.status_code == 200
    with SessionLocal() as db:
        key = db.get(Business, registration.json()["user"]["business_id"]).api_key
    token = client.post("/api/auth/login", json=credentials).json()["token"]
    auth = {"Authorization": f"Bearer {token}"}
    bot = client.post("/api/chatbots/", headers=auth, json={
        "name": "Support", "model": "gemini-test",
    }).json()
    snippet = client.get(f"/api/chatbots/{bot['id']}/snippet", headers=auth).json()
    assert "https://example.org/static/chat-widget.js" in snippet["script_tag"]
    assert 'data-chatbot-name="Support"' in snippet["script_tag"]

    monkeypatch.setattr(documents, "embed_texts", lambda texts: [[1., 0.] for _ in texts])
    monkeypatch.setattr(rag, "embed_text", lambda text: [1., 0.])
    upload = client.post("/api/documents/upload", headers=auth, files={
        "uploaded_file": ("../shipping.txt", b"Delivery takes three days."),
    })
    assert upload.json()["status"] == "completed"
    assert not (Path(settings.upload_dir) / "shipping.txt").exists()

    models = []

    def generate(prompt, system, model, temperature, max_tokens):
        models.append(model)
        return dict(text="Delivery takes three days.", model=model or settings.chat_model,
                    input_tokens=10, output_tokens=4, total_tokens=14)

    monkeypatch.setattr(rag, "generate_answer", generate)
    question = {"question": "How long does delivery take?"}
    for _ in range(2):
        reply = client.post("/api/chat/", headers={"X-Public-Key": bot["public_key"]}, json=question)
        assert reply.json()["match_count"] == 1
        assert reply.json()["results"] == []
    private = client.post("/api/chat/", headers={"X-API-Key": key}, json=question)
    assert private.json()["results"][0]["chunk_text"] == "Delivery takes three days."
    assert models == ["gemini-test", None]
