import pytest

from app import create_app
from app.config import load_config


def test_health_reports_version(anonymous):
    response = anonymous.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "version": "abc123", "deployed_by": "tests"}


def test_health_reports_database_failure():
    app = create_app({"SQLALCHEMY_DATABASE_URI": "sqlite:////missing/folder/x.db"})
    assert app.test_client().get("/health").status_code == 503


def test_dashboard_counts(client, make_course, make_student):
    make_course()
    make_student()
    page = client.get("/").data.decode()
    assert "<dt>Students</dt><dd>1</dd>" in page
    assert "0 of 2" in page


def test_production_requires_secret_key(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.delenv("SECRET_KEY", raising=False)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        load_config()


def test_postgres_url_gets_driver(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql://u:p@host/db?sslmode=require")
    expected = "postgresql+psycopg://u:p@host/db?sslmode=require"
    assert load_config()["SQLALCHEMY_DATABASE_URI"] == expected


def test_init_db_creates_admin_once(app, monkeypatch):
    monkeypatch.setenv("ADMIN_USERNAME", "owner")
    monkeypatch.setenv("ADMIN_PASSWORD", "secret")
    runner = app.test_cli_runner()
    assert "Created administrator" in runner.invoke(args=["init-db"]).output
    assert "Created" not in runner.invoke(args=["init-db"]).output


def test_sample_records(app, client):
    app.test_cli_runner().invoke(args=["seed-demo"])
    assert b"4 of 5" in client.get("/").data
