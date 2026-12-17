from app.data.models import Role
from conftest import PASSWORD

NEW_USER = {"email": "nueva@example.com", "password": PASSWORD}


def test_login_sets_a_protected_cookie(make_user, log_in):
    make_user()

    response = log_in("OPERADOR@example.com")

    assert response.status_code == 200
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "secure" in cookie
    assert "samesite=strict" in cookie


def test_password_is_not_stored_in_plain_text(make_user):
    assert PASSWORD not in make_user().password_hash


def test_wrong_password_and_unknown_email_look_the_same(make_user, log_in):
    make_user()

    wrong_password = log_in("operador@example.com", "incorrecta")
    unknown_email = log_in("nadie@example.com")

    assert wrong_password.status_code == unknown_email.status_code == 401
    assert wrong_password.json() == unknown_email.json()


def test_inactive_user_loses_access(app, make_user, log_in, client):
    user = make_user()
    log_in(user.email)

    with app.state.session_factory() as session:
        session.get(type(user), user.id).is_active = False
        session.commit()

    assert client.get("/auth/me").status_code == 401


def test_logout_ends_the_session(make_user, log_in, client):
    log_in(make_user().email)
    assert client.get("/auth/me").status_code == 200

    client.post("/auth/logout")

    assert client.get("/auth/me").status_code == 401


def test_forged_cookie_is_rejected(client):
    client.cookies.set("session", "no-es-un-token")

    assert client.get("/auth/me").status_code == 401


def test_login_attempts_are_limited(make_user, log_in):
    make_user()
    for _ in range(5):
        assert log_in("operador@example.com", "incorrecta").status_code == 401

    assert log_in("operador@example.com").status_code == 429


def test_only_admins_create_users(make_user, log_in, client):
    assert client.post("/users", json=NEW_USER).status_code == 401

    log_in(make_user().email)

    assert client.post("/users", json=NEW_USER).status_code == 403


def test_admin_creates_a_user_once(make_user, log_in, client):
    log_in(make_user("admin@example.com", Role.ADMIN).email)

    created = client.post("/users", json=NEW_USER)
    repeated = client.post("/users", json=NEW_USER)

    assert created.status_code == 201
    assert created.json()["role"] == "operator"
    assert "password" not in created.text
    assert repeated.status_code == 409


def test_validation_errors_do_not_echo_the_password(client):
    response = client.post(
        "/auth/login", json={"email": "no-es-correo", "password": "valor-reservado"}
    )

    assert response.status_code == 422
    assert "valor-reservado" not in response.text
