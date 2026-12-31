"""Course management and student enrollment."""

from flask import Blueprint, current_app, flash, redirect, render_template, url_for
from flask_login import login_required
from sqlalchemy.exc import IntegrityError

from .extensions import db
from .forms import ActionForm, CourseForm, EnrollForm
from .models import Course, Enrollment, Student

bp = Blueprint("courses", __name__, url_prefix="/courses")


@bp.get("/")
@login_required
def index():
    courses = db.session.scalars(db.select(Course).order_by(Course.code)).all()
    return render_template("courses/index.html", courses=courses)


def _enroll_form(course):
    enrolled = db.select(Enrollment.student_id).filter_by(course_id=course.id)
    available = db.session.scalars(
        db.select(Student).where(Student.id.not_in(enrolled)).order_by(Student.roll_number)
    ).all()
    form = EnrollForm()
    form.student_id.choices = [(s.id, f"{s.roll_number}: {s.name}") for s in available]
    return form


@bp.get("/<int:course_id>")
@login_required
def detail(course_id):
    course = db.get_or_404(Course, course_id)
    return render_template(
        "courses/detail.html",
        course=course,
        enroll_form=_enroll_form(course),
        action_form=ActionForm(),
    )


@bp.route("/new", methods=["GET", "POST"])
@login_required
def create():
    return _edit(Course(), "Add course")


@bp.route("/<int:course_id>/edit", methods=["GET", "POST"])
@login_required
def edit(course_id):
    return _edit(db.get_or_404(Course, course_id), "Edit course")


def _edit(course, heading):
    form = CourseForm(obj=course)
    if form.validate_on_submit():
        enrolled = len(course.enrollments)
        if form.capacity.data < enrolled:
            form.capacity.errors = [f"{enrolled} students are already enrolled."]
        else:
            form.populate_obj(course)
            db.session.add(course)
            try:
                db.session.commit()
            except IntegrityError:
                db.session.rollback()
                flash("Another course already has that code.", "error")
            else:
                current_app.logger.info("Course %s saved", course.id)
                flash(f"{course.code} was saved.", "success")
                return redirect(url_for("courses.detail", course_id=course.id))
    return render_template(
        "form.html", form=form, heading=heading, cancel_url=url_for("courses.index")
    )


@bp.post("/<int:course_id>/delete")
@login_required
def delete(course_id):
    course = db.get_or_404(Course, course_id)
    code = course.code
    db.session.delete(course)
    db.session.commit()
    current_app.logger.info("Course %s deleted", course_id)
    flash(f"{code} was deleted.", "success")
    return redirect(url_for("courses.index"))


@bp.post("/<int:course_id>/enroll")
@login_required
def enroll(course_id):
    # Lock the course row so two requests cannot both take the last seat.
    course = db.first_or_404(db.select(Course).filter_by(id=course_id).with_for_update())
    form = _enroll_form(course)
    if course.is_full:
        flash("This course is full.", "error")
    elif form.validate_on_submit():
        db.session.add(Enrollment(student_id=form.student_id.data, course_id=course.id))
        try:
            db.session.commit()
            flash("The student was enrolled.", "success")
        except IntegrityError:
            db.session.rollback()
            flash("That student is already enrolled.", "error")
    else:
        flash("Choose a student who is not already enrolled.", "error")
    return redirect(url_for("courses.detail", course_id=course_id))


@bp.post("/<int:course_id>/enrollments/<int:enrollment_id>/remove")
@login_required
def unenroll(course_id, enrollment_id):
    enrollment = db.first_or_404(
        db.select(Enrollment).filter_by(id=enrollment_id, course_id=course_id)
    )
    db.session.delete(enrollment)
    db.session.commit()
    flash("The student was removed from the course.", "success")
    return redirect(url_for("courses.detail", course_id=course_id))
