"""Student management: list, search, add, view, edit and delete."""

from flask import Blueprint, current_app, flash, redirect, render_template, request, url_for
from flask_login import login_required
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .forms import ActionForm, StudentForm
from .models import Student

bp = Blueprint("students", __name__, url_prefix="/students")


@bp.get("/")
@login_required
def index():
    search = request.args.get("q", "").strip()
    query = db.select(Student).order_by(Student.roll_number)
    if search:
        query = query.where(
            db.or_(
                Student.name.icontains(search, autoescape=True),
                Student.roll_number.icontains(search, autoescape=True),
                Student.department.icontains(search, autoescape=True),
            )
        )
    students = db.session.scalars(query).all()
    return render_template("students/index.html", students=students, search=search)


@bp.get("/<int:student_id>")
@login_required
def detail(student_id):
    student = db.get_or_404(Student, student_id)
    return render_template("students/detail.html", student=student, action_form=ActionForm())


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    return _edit(Student(), "Add student")


@bp.route("/<int:student_id>/edit", methods=["GET", "POST"])
@login_required
def edit(student_id):
    return _edit(db.get_or_404(Student, student_id), "Edit student")


def _edit(student, heading):
    form = StudentForm(obj=student)
    if form.validate_on_submit():
        form.populate_obj(student)
        db.session.add(student)
        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            flash("Another student already has that roll number or email.", "error")
        else:
            current_app.logger.info("Student %s saved", student.id)
            flash(f"{student.name} was saved.", "success")
            return redirect(url_for("students.detail", student_id=student.id))
    return render_template(
        "form.html", form=form, heading=heading, cancel_url=url_for("students.index")
    )


@bp.post("/<int:student_id>/delete")
@login_required
def delete(student_id):
    student = db.get_or_404(Student, student_id)
    name = student.name
    db.session.delete(student)
    db.session.commit()
    current_app.logger.info("Student %s deleted", student_id)
    flash(f"{name} was deleted.", "success")
    return redirect(url_for("students.index"))
