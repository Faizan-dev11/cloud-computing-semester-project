import pytest

from app import create_app
from app.extensions import db
from app.models import Course, Student, User


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test",
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "WTF_CSRF_ENABLED": False,
            "APP_VERSION": "abc123",
            "DEPLOYED_BY": "tests",
        }
    )
    with app.app_context():
        db.create_all()
        user = User(username="admin")
        user.set_password("correct-password")
        db.session.add(user)
        db.session.commit()
        yield app
        db.session.remove()
        db.drop_all()
        db.engine.dispose()


@pytest.fixture
def anonymous(app):
    return app.test_client()


@pytest.fixture
def client(app):
    client = app.test_client()
    client.post("/login", data={"username": "admin", "password": "correct-password"})
    return client


@pytest.fixture
def make_student(app):
    def make(number=1, **values):
        data = {
            "roll_number": f"SE-{number:03}",
            "name": f"Student {number}",
            "email": f"student{number}@example.com",
            "department": "Software Engineering",
            "semester": 7,
        } | values
        student = Student(**data)
        db.session.add(student)
        db.session.commit()
        return student

    return make


@pytest.fixture
def make_course(app):
    def make(code="CC-401", capacity=2):
        course = Course(
            code=code, title="Cloud Computing", instructor="A", credit_hours=3, capacity=capacity
        )
        db.session.add(course)
        db.session.commit()
        return course

    return make
