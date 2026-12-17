import pytest
from fastapi.testclient import TestClient

from app.web import create_site


@pytest.fixture
def site(settings, database, tmp_path):
    (tmp_path / "index.html").write_text("<h1>Triage</h1>")
    return TestClient(create_site(settings, tmp_path), base_url="https://testserver")


def test_the_interface_and_the_api_share_one_origin(site):
    assert "Triage" in site.get("/").text
    assert site.get("/api/health").json() == {"status": "ok"}
    assert site.get("/api/docs").status_code == 404


def test_responses_carry_security_headers(site):
    headers = site.get("/").headers

    assert headers["x-content-type-options"] == "nosniff"
    assert "default-src 'self'" in headers["content-security-policy"]


def test_upload_limit_applies_under_the_prefix(site, settings):
    size = settings.max_upload_bytes // 2

    response = site.post("/api/documents", files={"file": ("a.txt", b"x" * size)})

    # Pasa el límite de tamaño y se detiene en la sesión, no en el 413 de las demás rutas.
    assert response.status_code == 401
