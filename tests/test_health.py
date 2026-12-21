from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_root():
    response = client.get("/")
    assert response.status_code == 200
    if "text/html" in response.headers["content-type"]:
        assert 'id="root"' in response.text
        for route in ("/login", "/register", "/dashboard"):
            assert client.get(route).text == response.text
        import re
        script = re.search(r'src="(/static/js/[^"]+)"', response.text)
        assert script and client.get(script[1]).status_code == 200
    else:
        assert response.json()["name"] == "RAGBot"
    assert client.get("/static/chat-widget.js").status_code == 200
    assert client.get("/api/missing").status_code == 404
