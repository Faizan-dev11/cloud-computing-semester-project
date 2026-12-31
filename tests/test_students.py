from app.extensions import db
from app.models import Student

VALID = {
    "roll_number": "se-010",
    "name": "Test Person",
    "email": "Test@example.com",
    "department": "Software Engineering",
    "semester": "7",
}


def test_create_student(client):
    response = client.post("/students/new", data=VALID, follow_redirects=True)
    assert b"Test Person was saved" in response.data
    student = db.session.scalar(db.select(Student))
    assert (student.roll_number, student.email) == ("SE-010", "test@example.com")


def test_invalid_values_are_rejected(client):
    response = client.post("/students/new", data=VALID | {"email": "nope", "semester": "9"})
    assert b"Invalid email address" in response.data
    assert b"between 1 and 8" in response.data
    assert db.session.scalar(db.select(Student)) is None


def test_duplicate_roll_number_is_rejected(client, make_student):
    make_student(roll_number="SE-010")
    response = client.post("/students/new", data=VALID)
    assert b"already has that roll number or email" in response.data


def test_edit_student(client, make_student):
    student = make_student()
    client.post(f"/students/{student.id}/edit", data=VALID)
    db.session.refresh(student)
    assert student.name == "Test Person"


def test_duplicate_on_edit_is_rejected(client, make_student):
    make_student(roll_number="SE-010")
    other = make_student(2)
    response = client.post(f"/students/{other.id}/edit", data=VALID)
    assert b"already has that roll number or email" in response.data


def test_search(client, make_student):
    make_student(1, name="Alpha")
    make_student(2, name="Beta")
    page = client.get("/students/?q=alph").data
    assert b"Alpha" in page and b"Beta" not in page


def test_delete_student(client, make_student):
    student = make_student()
    client.post(f"/students/{student.id}/delete")
    assert db.session.scalar(db.select(Student)) is None


def test_missing_student_shows_404(client):
    assert client.get("/students/999").status_code == 404
