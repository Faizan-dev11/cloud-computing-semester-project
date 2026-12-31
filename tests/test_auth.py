import pytest


@pytest.mark.parametrize("path", ["/", "/students/", "/courses/", "/students/new"])
def test_pages_require_sign_in(anonymous, path):
    response = anonymous.get(path)
    assert response.status_code == 302
    assert "/login" in response.location


def test_wrong_password_is_rejected(anonymous):
    response = anonymous.post("/login", data={"username": "admin", "password": "wrong"})
    assert b"incorrect" in response.data
    assert anonymous.get("/").status_code == 302


def test_sign_out(client):
    assert client.get("/").status_code == 200
    client.post("/logout")
    assert client.get("/").status_code == 302


@pytest.mark.parametrize(
    ("target", "expected"),
    [("/courses/", "/courses/"), ("https://evil.example", "/"), ("//evil.example", "/")],
)
def test_redirect_after_sign_in_stays_on_site(anonymous, target, expected):
    response = anonymous.post(
        "/login",
        query_string={"next": target},
        data={"username": "admin", "password": "correct-password"},
    )
    assert response.location == expected


def test_forms_reject_missing_csrf_token(app, client):
    app.config["WTF_CSRF_ENABLED"] = True
    assert client.post("/logout").status_code == 400
