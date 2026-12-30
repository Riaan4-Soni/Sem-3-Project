"""
Shared + Member 1 models (8 tables).
Exact table/column/class names follow docs/RULEBOOK.md Section 3.1.
"""
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from app import db


def utcnow():
    return datetime.now(timezone.utc)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")  # student | uploader | admin

    # Streak & global leaderboard points live directly on User (no extra tables needed)
    current_streak = db.Column(db.Integer, nullable=False, default=0)
    longest_streak = db.Column(db.Integer, nullable=False, default=0)
    last_study_date = db.Column(db.Date, nullable=True)
    total_points = db.Column(db.Integer, nullable=False, default=0)

    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def set_password(self, password: str) -> None:
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def __repr__(self) -> str:
        return f"<User {self.username} ({self.role})>"


class Exam(db.Model):
    __tablename__ = "exams"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    syllabus_text = db.Column(db.Text, default="")
    exam_format = db.Column(db.Text, default="")
    target_date = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published | archived
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    subjects = db.relationship("Subject", backref="exam", lazy=True)


class Subject(db.Model):
    __tablename__ = "subjects"

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published | archived
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    modules = db.relationship("Module", backref="subject", lazy=True, order_by="Module.display_order")


class Module(db.Model):
    __tablename__ = "modules"

    id = db.Column(db.Integer, primary_key=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    description = db.Column(db.Text, default="")
    display_order = db.Column(db.Integer, nullable=False, default=0)
    is_required = db.Column(db.Boolean, nullable=False, default=True)
    pass_threshold = db.Column(db.Float, nullable=False, default=60.0)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published | archived


class Question(db.Model):
    __tablename__ = "questions"

    id = db.Column(db.Integer, primary_key=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=True)
    topic = db.Column(db.String(120), nullable=False, index=True, default="General")
    subtopic = db.Column(db.String(120), nullable=True)
    question_text = db.Column(db.Text, nullable=False)
    options = db.Column(db.JSON, nullable=False)  # {"a": "...", "b": "...", "c": "...", "d": "..."}
    correct_answer = db.Column(db.String(10), nullable=False)  # option key e.g. "b"
    explanation = db.Column(db.Text, default="")
    difficulty = db.Column(db.String(10), nullable=False, default="medium")  # easy | medium | hard
    marks = db.Column(db.Float, nullable=False, default=1.0)
    review_link = db.Column(db.String(500), nullable=True)
    source = db.Column(db.String(500), nullable=True)  # optional reference citation or YouTube URL
    content_hash = db.Column(db.String(64), nullable=False, index=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    is_flagged = db.Column(db.Boolean, nullable=False, default=False)
    flag_reason = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published | archived
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    def to_snapshot(self) -> dict:
        return {
            "question_text": self.question_text,
            "options": self.options,
            "correct_answer": self.correct_answer,
            "explanation": self.explanation or "",
            "topic": self.topic,
            "subtopic": self.subtopic,
            "difficulty": self.difficulty,
            "marks": self.marks,
            "review_link": self.review_link,
            "source": self.source,
            "module_id": self.module_id,
            "subject_id": self.subject_id,
            "exam_id": self.exam_id,
        }


class Quiz(db.Model):
    __tablename__ = "quizzes"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(160), nullable=False)
    description = db.Column(db.Text, default="")
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=True)
    quiz_type = db.Column(db.String(20), nullable=False, default="official")  # official | practice
    is_competitive = db.Column(db.Boolean, nullable=False, default=True)
    allow_confidence = db.Column(db.Boolean, nullable=False, default=True)
    randomize_questions = db.Column(db.Boolean, nullable=False, default=True)
    randomize_options = db.Column(db.Boolean, nullable=False, default=True)
    time_limit_seconds = db.Column(db.Integer, nullable=True)
    max_attempts = db.Column(db.Integer, nullable=True)
    version = db.Column(db.Integer, nullable=False, default=1)
    status = db.Column(db.String(20), nullable=False, default="draft")  # draft | published | archived
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    quiz_questions = db.relationship(
        "QuizQuestion", backref="quiz", lazy=True, cascade="all, delete-orphan", order_by="QuizQuestion.display_order"
    )


class QuizQuestion(db.Model):
    __tablename__ = "quiz_questions"
    __table_args__ = (db.UniqueConstraint("quiz_id", "question_id", name="uq_quiz_question"),)

    id = db.Column(db.Integer, primary_key=True)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    display_order = db.Column(db.Integer, nullable=False, default=0)

    question = db.relationship("Question", lazy=True)


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.Integer, primary_key=True)
    actor_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    action = db.Column(db.String(60), nullable=False)
    entity_type = db.Column(db.String(40), nullable=False)
    entity_id = db.Column(db.Integer, nullable=True)
    details = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
