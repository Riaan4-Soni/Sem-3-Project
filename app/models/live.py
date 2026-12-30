"""
Member 3 models (5 tables).
Exact table/column/class names follow docs/RULEBOOK.md Section 3.3.
Live Quiz Rooms (LiveSession, LiveParticipant, LiveAnswer) moved to PART B — Future Scope.
"""
from app import db
from app.models.core import utcnow


class CustomQuizCollection(db.Model):
    __tablename__ = "custom_quiz_collections"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=True)
    exam_id = db.Column(db.Integer, db.ForeignKey("exams.id"), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    module_ids = db.Column(db.JSON, nullable=False, default=list)
    topic_filters = db.Column(db.JSON, nullable=True)
    difficulty_filter = db.Column(db.String(10), nullable=True)
    question_count = db.Column(db.Integer, nullable=False, default=10)
    source_friend_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class Friendship(db.Model):
    __tablename__ = "friendships"
    __table_args__ = (db.UniqueConstraint("requester_id", "receiver_id", name="uq_friendship_pair"),)

    id = db.Column(db.Integer, primary_key=True)
    requester_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    receiver_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="pending")  # pending | accepted | declined
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    responded_at = db.Column(db.DateTime(timezone=True), nullable=True)


class ModuleProgress(db.Model):
    __tablename__ = "module_progress"
    __table_args__ = (db.UniqueConstraint("user_id", "module_id", name="uq_user_module_progress"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    subject_id = db.Column(db.Integer, db.ForeignKey("subjects.id"), nullable=False)
    module_id = db.Column(db.Integer, db.ForeignKey("modules.id"), nullable=False)
    best_score_pct = db.Column(db.Float, nullable=False, default=0.0)
    latest_score_pct = db.Column(db.Float, nullable=False, default=0.0)
    attempts_count = db.Column(db.Integer, nullable=False, default=0)
    is_passed = db.Column(db.Boolean, nullable=False, default=False)
    passed_at = db.Column(db.DateTime(timezone=True), nullable=True)


class Achievement(db.Model):
    __tablename__ = "achievements"

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    name = db.Column(db.String(80), nullable=False)
    description = db.Column(db.String(255), default="")
    category = db.Column(db.String(30), nullable=False, default="performance")
    icon = db.Column(db.String(50), nullable=False, default="bi-trophy")


class UserAchievement(db.Model):
    __tablename__ = "user_achievements"
    __table_args__ = (db.UniqueConstraint("user_id", "achievement_id", name="uq_user_achievement"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    achievement_id = db.Column(db.Integer, db.ForeignKey("achievements.id"), nullable=False)
    unlocked_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
