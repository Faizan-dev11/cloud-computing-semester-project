"""Commands: `flask init-db` and `flask seed-demo`."""

import os

import click

from .extensions import db
from .models import Course, Enrollment, Student, User


def register(app):
    app.cli.add_command(init_db)
    app.cli.add_command(seed_demo)


@click.command("init-db")
def init_db():
    """Create missing tables and the administrator account."""
    db.create_all()
    username = os.environ.get("ADMIN_USERNAME", "admin")
    password = os.environ.get("ADMIN_PASSWORD")
    if db.session.scalar(db.select(User).filter_by(username=username)):
        click.echo("Database ready.")
        return
    if not password:
        raise click.ClickException("Set ADMIN_PASSWORD to create the administrator account.")
    user = User(username=username)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    click.echo(f"Database ready. Created administrator '{username}'.")


@click.command("seed-demo")
def seed_demo():
    """Add invented sample records for a demonstration. Does nothing if students exist."""
    if db.session.scalar(db.select(Student).limit(1)):
        click.echo("Students already exist, so nothing was added.")
        return
    people = [
        ("SE-001", "Sample Student One", "Software Engineering", 7),
        ("SE-002", "Sample Student Two", "Software Engineering", 7),
        ("CS-001", "Sample Student Three", "Computer Science", 5),
        ("CS-002", "Sample Student Four", "Computer Science", 3),
        ("DS-001", "Sample Student Five", "Data Science", 5),
        ("AI-001", "Sample Student Six", "Artificial Intelligence", 1),
    ]
    students = [
        Student(
            roll_number=roll,
            name=name,
            email=f"{roll.lower()}@example.com",
            department=department,
            semester=semester,
        )
        for roll, name, department, semester in people
    ]
    courses = [
        Course(code="CC-401", title="Cloud Computing", instructor="Sample Instructor A",
               credit_hours=3, capacity=5),
        Course(code="SE-305", title="Software Testing", instructor="Sample Instructor B",
               credit_hours=3, capacity=8),
        Course(code="DB-202", title="Database Systems", instructor="Sample Instructor C",
               credit_hours=4, capacity=6),
    ]
    db.session.add_all(students + courses)
    for course, members in zip(courses, (students[:4], students[1:3], students[2:5]), strict=True):
        for student in members:
            db.session.add(Enrollment(student=student, course=course))
    db.session.commit()
    click.echo("Sample records added.")
