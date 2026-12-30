"""Re-export all 19 models so everyone can import from `app.models`."""
from app.models.core import (
    AuditLog,
    Exam,
    Module,
    Question,
    Quiz,
    QuizQuestion,
    Subject,
    User,
    utcnow,
)
from app.models.learning import (
    AttemptItem,
    MistakeEntry,
    QuizAttempt,
    RevisionSchedule,
    StudyPlanTask,
    UserExamGoal,
)
from app.models.live import (
    Achievement,
    CustomQuizCollection,
    Friendship,
    ModuleProgress,
    UserAchievement,
)

__all__ = [
    "utcnow",
    "User",
    "Exam",
    "Subject",
    "Module",
    "Question",
    "Quiz",
    "QuizQuestion",
    "AuditLog",
    "QuizAttempt",
    "AttemptItem",
    "MistakeEntry",
    "RevisionSchedule",
    "UserExamGoal",
    "StudyPlanTask",
    "CustomQuizCollection",
    "Friendship",
    "ModuleProgress",
    "Achievement",
    "UserAchievement",
]
