"""Summary statistics."""

from flask import Blueprint, render_template
from flask_login import login_required

from .extensions import db
from .models import Course, Enrollment, Student

bp = Blueprint("dashboard", __name__)


def _count(model):
    return db.session.scalar(db.select(db.func.count()).select_from(model))


@bp.get("/")
@login_required
def index():
    enrolled = db.func.count(Enrollment.id)
    courses = db.session.execute(
        db.select(Course.id, Course.code, Course.title, Course.capacity, enrolled.label("enrolled"))
        .outerjoin(Enrollment)
        .group_by(Course.id)
        .order_by(enrolled.desc(), Course.code)
        .limit(6)
    ).all()
    total = db.func.count(Student.id)
    departments = db.session.execute(
        db.select(Student.department, total.label("total"))
        .group_by(Student.department)
        .order_by(total.desc(), Student.department)
    ).all()
    recent = db.session.scalars(
        db.select(Student).order_by(Student.created_at.desc(), Student.id.desc()).limit(5)
    ).all()
    stats = {
        "Students": _count(Student),
        "Courses": _count(Course),
        "Enrollments": _count(Enrollment),
        "Departments": len(departments),
    }
    return render_template(
        "dashboard.html", stats=stats, courses=courses, departments=departments, recent=recent
    )
