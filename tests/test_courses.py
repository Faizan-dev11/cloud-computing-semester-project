from app.extensions import db
from app.models import Course, Enrollment

VALID = {
    "code": "cc-401",
    "title": "Cloud Computing",
    "instructor": "A",
    "credit_hours": "3",
    "capacity": "30",
}


def _enroll(client, course, student):
    return client.post(
        f"/courses/{course.id}/enroll", data={"student_id": student.id}, follow_redirects=True
    )


def _count():
    return db.session.scalar(db.select(db.func.count()).select_from(Enrollment))


def test_create_course(client):
    client.post("/courses/new", data=VALID)
    assert db.session.scalar(db.select(Course)).code == "CC-401"


def test_duplicate_code_is_rejected(client, make_course):
    make_course()
    assert b"already has that code" in client.post("/courses/new", data=VALID).data


def test_enroll_and_remove(client, make_course, make_student):
    course, student = make_course(), make_student()
    assert b"was enrolled" in _enroll(client, course, student).data
    enrollment = db.session.scalar(db.select(Enrollment))
    client.post(f"/courses/{course.id}/enrollments/{enrollment.id}/remove")
    assert _count() == 0


def test_cannot_enroll_twice(client, make_course, make_student):
    course, student = make_course(), make_student()
    _enroll(client, course, student)
    assert b"not already enrolled" in _enroll(client, course, student).data
    assert _count() == 1


def test_full_course_rejects_students(client, make_course, make_student):
    course = make_course(capacity=1)
    _enroll(client, course, make_student(1))
    assert b"course is full" in _enroll(client, course, make_student(2)).data
    assert _count() == 1


def test_capacity_cannot_drop_below_enrollment(client, make_course, make_student):
    course = make_course()
    for number in (1, 2):
        _enroll(client, course, make_student(number))
    response = client.post(f"/courses/{course.id}/edit", data=VALID | {"capacity": "1"})
    assert b"2 students are already enrolled" in response.data


def test_deleting_course_removes_enrollments(client, make_course, make_student):
    course = make_course()
    _enroll(client, course, make_student())
    client.post(f"/courses/{course.id}/delete")
    assert _count() == 0
