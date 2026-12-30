from flask import Blueprint, render_template
from flask_login import login_required

from app.auth.decorators import role_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/admin")
@role_required("admin", "uploader")
def dashboard():
    return render_template(
        "placeholder.html",
        owner="Member 1",
        title="Admin Quiz Dashboard",
        routes=[
            "/admin/subjects",
            "/admin/exams",
            "/admin/quizzes",
            "/admin/questions/new (GUI Question Builder)",
            "/admin/import (JSON / Python dict)",
            "/admin/analytics",
            "/admin/audit-logs",
        ],
    )


@admin_bp.route("/exams")
@login_required
def exams():
    return render_template(
        "placeholder.html",
        owner="Member 1",
        title="Exam Catalogue",
        routes=["/exams", "/exams/<id>"],
    )
