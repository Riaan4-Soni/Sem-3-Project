from flask import Blueprint, render_template
from flask_login import login_required

learning_bp = Blueprint("learning", __name__)


@learning_bp.route("/quiz")
@login_required
def quiz_home():
    return render_template(
        "placeholder.html",
        owner="Member 2",
        title="Quizzes & Practice",
        routes=["/quiz", "/quiz/start/<quiz_id>", "/quiz/practice", "/quiz/attempt/<id>"],
    )


@learning_bp.route("/revision")
@login_required
def revision_home():
    return render_template(
        "placeholder.html",
        owner="Member 2",
        title="Mistake Notebook & Spaced Repetition",
        routes=["/revision", "/revision/mistake-quiz", "/revision/confidence"],
    )


@learning_bp.route("/deadline")
@login_required
def deadline_home():
    return render_template(
        "placeholder.html",
        owner="Member 2",
        title="Deadline Guard & Readiness",
        routes=["/deadline", "/deadline/goals"],
    )
