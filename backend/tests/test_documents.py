from uuid import UUID

import pytest

from app.data import document_repository
from app.data.models import DocumentStatus, Role
from app.llm.provider import PermanentLLMError, TransientLLMError
from app.llm.fake import FakeProvider
from app.services import ingestion_service

MANUAL = ("manual.md", b"# Cola atascada\n\nReiniciar los workers.")


@pytest.fixture
def queue(app) -> list[UUID]:
    queued = []
    app.state.enqueue_document = queued.append
    return queued


@pytest.fixture
def admin(make_user, log_in):
    log_in(make_user("admin@example.com", Role.ADMIN).email)


def upload(client, name: str = MANUAL[0], content: bytes = MANUAL[1]):
    return client.post("/documents", files={"file": (name, content)})


def test_upload_is_queued_as_pending(client, admin, queue):
    response = upload(client)

    assert response.status_code == 202
    assert response.json()["status"] == "pending"
    assert queue == [UUID(response.json()["id"])]


def test_same_content_is_stored_once(app, client, admin, queue):
    first = upload(client)
    ingestion_service.process(app.state.session_factory, queue[0], FakeProvider())

    second = upload(client, name="copia.md")

    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert len(queue) == 1


def test_processing_twice_does_not_duplicate_chunks(app, client, admin, queue):
    document_id = upload(client).json()["id"]

    for _ in range(2):
        ingestion_service.process(app.state.session_factory, queue[0], FakeProvider())

    detail = client.get(f"/documents/{document_id}").json()
    assert detail["status"] == "ready"
    assert detail["chunk_count"] == 1
    with app.state.session_factory() as session:
        assert document_repository.get(session, queue[0]).content is None


def test_temporary_failure_can_be_retried(app, client, admin, queue):
    document_id = upload(client).json()["id"]
    failing = FakeProvider(failure=TransientLLMError("saturado"))

    with pytest.raises(TransientLLMError):
        ingestion_service.process(app.state.session_factory, queue[0], failing)
    ingestion_service.process(app.state.session_factory, queue[0], FakeProvider())

    assert client.get(f"/documents/{document_id}").json()["status"] == "ready"


def test_permanent_failure_is_recorded_and_can_be_uploaded_again(app, client, admin, queue):
    document_id = upload(client).json()["id"]
    failing = FakeProvider(failure=PermanentLLMError("clave no válida"))

    ingestion_service.process(app.state.session_factory, queue[0], failing)

    detail = client.get(f"/documents/{document_id}").json()
    assert (detail["status"], detail["error"]) == ("failed", "clave no válida")
    assert upload(client).json()["status"] == DocumentStatus.PENDING
    assert len(queue) == 2


def test_operators_can_read_but_not_upload_or_delete(app, client, make_user, log_in, queue):
    log_in(make_user("admin@example.com", Role.ADMIN).email)
    document_id = upload(client).json()["id"]
    log_in(make_user().email)

    assert client.get("/documents").status_code == 200
    assert upload(client).status_code == 403
    assert client.delete(f"/documents/{document_id}").status_code == 403


def test_admin_deletes_a_document(client, admin, queue):
    document_id = upload(client).json()["id"]

    assert client.delete(f"/documents/{document_id}").status_code == 204
    assert client.get(f"/documents/{document_id}").status_code == 404


@pytest.mark.parametrize(
    "name, content, expected",
    [("script.exe", b"MZ", 415), ("vacio.txt", b"", 422)],
)
def test_invalid_files_are_rejected(client, admin, queue, name, content, expected):
    assert upload(client, name, content).status_code == expected
    assert queue == []


def test_large_files_are_rejected(settings, client, admin, queue):
    content = b"a" * (settings.max_upload_bytes + 20_000)

    assert upload(client, "grande.txt", content).status_code == 413


def test_filename_loses_any_path(client, admin, queue):
    assert upload(client, "../../etc/manual.md").json()["filename"] == "manual.md"


def test_requests_per_user_are_limited(settings, client, admin):
    for _ in range(settings.api_requests_per_minute):
        client.get("/documents")

    assert client.get("/documents").status_code == 429
