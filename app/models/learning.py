"""
Member 2 models (6 tables).
Exact table/column/class names follow docs/RULEBOOK.md Section 3.2.
"""
from app import db
from app.models.core import utcnow


class QuizAttempt(db.Model):
    __tablename__ = "quiz_attempts"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    quiz_id = db.Column(db.Integer, db.ForeignKey("quizzes.id"), nullable=True)
    quiz_version = db.Column(db.Integer, nullable=False, default=1)
    collection_id = db.Column(db.Integer, db.ForeignKey("custom_quiz_collections.id"), nullable=True)
    source_type = db.Column(
        db.String(30), nullable=False, default="official_quiz"
    )  # official_quiz | custom_collection | mistake_quiz | revision_quiz | exam_practice
    is_competitive = db.Column(db.Boolean, nullable=False, default=True)
    status = db.Column(db.String(20), nullable=False, default="in_progress")  # in_progress | submitted | expired
    started_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    score = db.Column(db.Float, nullable=False, default=0.0)
    max_score = db.Column(db.Float, nullable=False, default=0.0)
    accuracy_pct = db.Column(db.Float, nullable=False, default=0.0)
    points_awarded = db.Column(db.Integer, nullable=False, default=0)
    time_taken_seconds = db.Column(db.Integer, nullable=False, default=0)

    items = db.relationship(
        "AttemptItem", backref="attempt", lazy=True, cascade="all, delete-orphan", order_by="AttemptItem.display_order"
    )


class AttemptItem(db.Model):
    __tablename__ = "attempt_items"
    __table_args__ = (db.UniqueConstraint("attempt_id", "question_id", name="uq_attempt_question"),)

    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("quiz_attempts.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id", ondelete="SET NULL"), nullable=True)
    display_order = db.Column(db.Integer, nullable=False, default=0)
    question_version = db.Column(db.Integer, nullable=False, default=1)
    question_snapshot = db.Column(db.JSON, nullable=False)
    selected_option = db.Column(db.String(10), nullable=True)
    is_correct = db.Column(db.Boolean, nullable=True)
    marks_awarded = db.Column(db.Float, nullable=False, default=0.0)
    confidence = db.Column(db.String(10), nullable=True)  # low | medium | high
    response_time_seconds = db.Column(db.Float, nullable=True)


class MistakeEntry(db.Model):
    __tablename__ = "mistake_entries"
    __table_args__ = (db.UniqueConstraint("user_id", "question_id", name="uq_user_mistake"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=False)
    last_selected_option = db.Column(db.String(10), nullable=False)
    wrong_count = db.Column(db.Integer, nullable=False, default=1)
    consecutive_correct = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="active")  # active | reviewed | resolved
    last_wrong_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    resolved_at = db.Column(db.DateTime(timezone=True), nullable=True)


class RevisionSchedule(db.Model):
    __tablename__ = "revision_schedules"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    question_id = db.Column(db.Integer, db.ForeignKey("questions.id"), nullable=True)
    topic = db.Column(db.String(120), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    interval_days = db.Column(db.Integer, nullable=False, default=1)
    ease_step = db.Column(db.Integer, nullable=False, default=0)  # index into [1, 3, 7, 14]
    due_date = db.Column(db.Date, nullable=False)
    last_reviewed_at = db.Column(db.DateTime(timezone=True), nullable=True)
    reason = db.Column(db.String(255), nullable=False, default="Scheduled for spaced repetition")


class UserExamGoal(db.Model):
    __tablename__ = "user_exam_goals"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=True)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    title = db.Column(db.String(120), nullable=False)
    exam_date = db.Column(db.Date, nullable=False)
    target_topics = db.Column(db.JSON, nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    tasks = db.relationship("StudyPlanTask", backref="goal", lazy=True, cascade="all, delete-orphan")


class StudyPlanTask(db.Model):
    __tablename__ = "study_plan_tasks"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    goal_id = db.Column(db.Integer, db.ForeignKey("user_exam_goals.id"), nullable=False)
    topic = db.Column(db.String(120), nullable=False)
    priority_score = db.Column(db.Float, nullable=False, default=0.0)
    reason = db.Column(db.String(255), nullable=False, default="")
    planned_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending | completed | overdue
