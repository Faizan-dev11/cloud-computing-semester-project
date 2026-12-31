"""Forms and their validation rules."""

from flask_wtf import FlaskForm
from wtforms import IntegerField, PasswordField, SelectField, StringField
from wtforms.validators import DataRequired, Email, InputRequired, Length, NumberRange

DEPARTMENTS = [
    "Computer Science",
    "Software Engineering",
    "Information Technology",
    "Artificial Intelligence",
    "Data Science",
]


def _strip(value):
    return value.strip() if value else value


def _upper(value):
    return value.strip().upper() if value else value


def _lower(value):
    return value.strip().lower() if value else value


class LoginForm(FlaskForm):
    username = StringField("Username", validators=[DataRequired(), Length(max=80)])
    password = PasswordField("Password", validators=[DataRequired()])


class StudentForm(FlaskForm):
    roll_number = StringField(
        "Roll number", filters=[_upper], validators=[DataRequired(), Length(max=20)]
    )
    name = StringField("Full name", filters=[_strip], validators=[DataRequired(), Length(max=120)])
    email = StringField(
        "Email", filters=[_lower], validators=[DataRequired(), Email(), Length(max=255)]
    )
    department = SelectField("Department", choices=DEPARTMENTS)
    semester = IntegerField("Semester", validators=[InputRequired(), NumberRange(min=1, max=8)])


class CourseForm(FlaskForm):
    code = StringField(
        "Course code", filters=[_upper], validators=[DataRequired(), Length(max=20)]
    )
    title = StringField("Title", filters=[_strip], validators=[DataRequired(), Length(max=120)])
    instructor = StringField(
        "Instructor", filters=[_strip], validators=[DataRequired(), Length(max=120)]
    )
    credit_hours = IntegerField(
        "Credit hours", validators=[InputRequired(), NumberRange(min=1, max=6)]
    )
    capacity = IntegerField("Capacity", validators=[InputRequired(), NumberRange(min=1, max=500)])


class EnrollForm(FlaskForm):
    student_id = SelectField("Student", coerce=int)


class ActionForm(FlaskForm):
    """An empty form that carries only the CSRF token, for delete buttons."""
