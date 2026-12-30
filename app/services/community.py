"""
Member 3 service module:
  - Custom Quiz Collections (query matching questions, create practice attempt)
  - Module Progress & Subject Completion (normalized scoring, official quizzes only)
  - Anti-Farming Points & Global / Module / Subject-Completion Leaderboards
  - Asia/Kolkata Daily Streaks & 14 Achievements Evaluator
  - Friends System (requests, accepted checks, stats, import module/subject/collection)
"""
from datetime import datetime, timedelta, timezone
import random
from zoneinfo import ZoneInfo

from sqlalchemy import func, or_

from app import db
from app.models import (
    Achievement,
    AttemptItem,
    CustomQuizCollection,
    Friendship,
    Module,
    ModuleProgress,
    Question,
    Quiz,
    QuizAttempt,
    Subject,
    User,
    UserAchievement,
    utcnow,
)

IST = ZoneInfo("Asia/Kolkata")


def local_today():
    return datetime.now(IST).date()


def _to_utc(dt):
    if dt is None:
        return None
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


# ---------------------------------------------------------------------------
# 1. Module Progress & Anti-Farming Points (called by hooks.py)
# ---------------------------------------------------------------------------

def update_module_progress(attempt_id: int) -> None:
    attempt = db.session.get(QuizAttempt, attempt_id)
    if not attempt or attempt.status != "submitted":
        return
    if attempt.source_type != "official_quiz" or not attempt.quiz_id:
        return

    quiz = db.session.get(Quiz, attempt.quiz_id)
    if not quiz or not quiz.module_id or not quiz.subject_id:
        return

    module = db.session.get(Module, quiz.module_id)
    if not module:
        return

    progress = ModuleProgress.query.filter_by(
        user_id=attempt.user_id, module_id=module.id
    ).first()
    if not progress:
        progress = ModuleProgress(
            user_id=attempt.user_id,
            subject_id=quiz.subject_id,
            module_id=module.id,
            best_score_pct=0.0,
            latest_score_pct=0.0,
            attempts_count=0,
            is_passed=False,
        )
        db.session.add(progress)

    progress.attempts_count += 1
    progress.latest_score_pct = float(attempt.accuracy_pct or 0.0)
    if progress.latest_score_pct > progress.best_score_pct:
        progress.best_score_pct = progress.latest_score_pct

    if not progress.is_passed and progress.best_score_pct >= module.pass_threshold:
        progress.is_passed = True
        progress.passed_at = utcnow()

    db.session.commit()


def award_quiz_points(attempt_id: int) -> int:
    """
    Fair anti-farming rules (docs/RULEBOOK.md Section 5.2):
      - Non-competitive or custom_collection attempts award 0 pts.
      - First submitted official attempt for a quiz awards round(accuracy_pct).
      - Replay within 24h awards 0 pts.
      - Replay after 24h awards only improvement over previous best.
    """
    attempt = db.session.get(QuizAttempt, attempt_id)
    if not attempt or attempt.status != "submitted":
        return 0
    if not attempt.is_competitive or attempt.source_type != "official_quiz" or not attempt.quiz_id:
        attempt.points_awarded = 0
        db.session.commit()
        return 0

    prev_attempts = (
        QuizAttempt.query.filter(
            QuizAttempt.user_id == attempt.user_id,
            QuizAttempt.quiz_id == attempt.quiz_id,
            QuizAttempt.status == "submitted",
            QuizAttempt.id != attempt.id,
        )
        .order_by(QuizAttempt.submitted_at.desc())
        .all()
    )

    new_acc = float(attempt.accuracy_pct or 0.0)
    if not prev_attempts:
        points = round(new_acc)
    else:
        now = _to_utc(attempt.submitted_at) or utcnow()
        last_time = _to_utc(prev_attempts[0].submitted_at)
        if last_time and (now - last_time) < timedelta(hours=24):
            points = 0
        else:
            prev_best = max(float(a.accuracy_pct or 0.0) for a in prev_attempts)
            points = max(0, round(new_acc - prev_best))

    attempt.points_awarded = points
    if points > 0:
        user = db.session.get(User, attempt.user_id)
        if user:
            user.total_points += points
    db.session.commit()
    return points


# ---------------------------------------------------------------------------
# 2. Streaks & 14 Achievements (called by hooks.py)
# ---------------------------------------------------------------------------

def update_user_streak(attempt_id: int) -> None:
    attempt = db.session.get(QuizAttempt, attempt_id)
    if not attempt or attempt.status != "submitted":
        return

    answered_count = AttemptItem.query.filter(
        AttemptItem.attempt_id == attempt.id,
        AttemptItem.selected_option.isnot(None),
    ).count()

    # Qualifying activity: >= 5 answered questions OR completed revision quiz
    if answered_count < 5 and attempt.source_type != "revision_quiz":
        return

    user = db.session.get(User, attempt.user_id)
    if not user:
        return

    today = local_today()
    if user.last_study_date == today:
        return
    if user.last_study_date == today - timedelta(days=1):
        user.current_streak += 1
    else:
        user.current_streak = 1

    user.last_study_date = today
    if user.current_streak > user.longest_streak:
        user.longest_streak = user.current_streak
    db.session.commit()


def _calculate_syllabus_mastery(user_id: int) -> float:
    """Average best official score across ALL published required modules."""
    required_modules = Module.query.filter_by(is_required=True, status="published").all()
    if not required_modules:
        return 0.0
    progress_map = {
        mp.module_id: mp.best_score_pct
        for mp in ModuleProgress.query.filter_by(user_id=user_id).all()
    }
    total = sum(progress_map.get(m.id, 0.0) for m in required_modules)
    return round(total / len(required_modules), 1)


def _has_completed_any_subject(user_id: int) -> bool:
    subjects = Subject.query.filter_by(status="published").all()
    passed_module_ids = {
        mp.module_id
        for mp in ModuleProgress.query.filter_by(user_id=user_id, is_passed=True).all()
    }
    for subject in subjects:
        required_ids = [
            m.id for m in Module.query.filter_by(subject_id=subject.id, is_required=True, status="published").all()
        ]
        if required_ids and all(mid in passed_module_ids for mid in required_ids):
            return True
    return False


def evaluate_achievements(attempt_id: int) -> list[dict]:
    attempt = db.session.get(QuizAttempt, attempt_id)
    if not attempt or attempt.status != "submitted":
        return []

    user = db.session.get(User, attempt.user_id)
    if not user:
        return []

    submitted_count = QuizAttempt.query.filter_by(user_id=user.id, status="submitted").count()
    passed_modules_count = ModuleProgress.query.filter_by(user_id=user.id, is_passed=True).count()
    mastery_pct = _calculate_syllabus_mastery(user.id)

    # Check comeback: improved >= 20% over any earlier attempt on the same quiz
    is_comeback = False
    if attempt.quiz_id:
        earlier = QuizAttempt.query.filter(
            QuizAttempt.user_id == user.id,
            QuizAttempt.quiz_id == attempt.quiz_id,
            QuizAttempt.status == "submitted",
            QuizAttempt.id != attempt.id,
        ).all()
        if earlier:
            min_earlier = min(float(a.accuracy_pct or 0.0) for a in earlier)
            if float(attempt.accuracy_pct or 0.0) - min_earlier >= 20.0:
                is_comeback = True

    conditions = {
        "first_quiz": submitted_count >= 1,
        "streak_2": user.current_streak >= 2 or user.longest_streak >= 2,
        "streak_7": user.current_streak >= 7 or user.longest_streak >= 7,
        "streak_14": user.current_streak >= 14 or user.longest_streak >= 14,
        "streak_30": user.current_streak >= 30 or user.longest_streak >= 30,
        "syllabus_50": mastery_pct >= 50.0,
        "syllabus_75": mastery_pct >= 75.0,
        "syllabus_90": mastery_pct >= 90.0,
        "syllabus_100": mastery_pct >= 100.0,
        "perfect_run": attempt.source_type == "official_quiz" and float(attempt.accuracy_pct or 0.0) >= 100.0,
        "module_master": passed_modules_count >= 1,
        "subject_champion": _has_completed_any_subject(user.id),
        "comeback": is_comeback,
        "consistent_learner": submitted_count >= 5,
    }

    existing_ids = {
        ua.achievement_id for ua in UserAchievement.query.filter_by(user_id=user.id).all()
    }
    newly_unlocked = []
    for ach in Achievement.query.all():
        if ach.id in existing_ids:
            continue
        if conditions.get(ach.code, False):
            db.session.add(UserAchievement(user_id=user.id, achievement_id=ach.id))
            newly_unlocked.append(
                {"code": ach.code, "name": ach.name, "description": ach.description, "icon": ach.icon}
            )

    if newly_unlocked:
        db.session.commit()
    return newly_unlocked


# ---------------------------------------------------------------------------
# 3. Leaderboards & Achievements Dashboard
# ---------------------------------------------------------------------------

def get_global_leaderboard(limit: int = 50) -> list[dict]:
    users = (
        User.query.filter_by(role="student")
        .order_by(User.total_points.desc(), User.longest_streak.desc(), User.username.asc())
        .limit(limit)
        .all()
    )
    return [
        {
            "rank": idx,
            "user_id": u.id,
            "username": u.username,
            "total_points": u.total_points,
            "current_streak": u.current_streak,
            "longest_streak": u.longest_streak,
        }
        for idx, u in enumerate(users, start=1)
    ]


def get_module_leaderboard(module_id: int, limit: int = 50) -> list[dict]:
    rows = (
        db.session.query(ModuleProgress, User)
        .join(User, User.id == ModuleProgress.user_id)
        .filter(ModuleProgress.module_id == module_id)
        .order_by(ModuleProgress.best_score_pct.desc(), ModuleProgress.attempts_count.asc(), User.username.asc())
        .limit(limit)
        .all()
    )
    return [
        {
            "rank": idx,
            "user_id": u.id,
            "username": u.username,
            "best_score_pct": round(mp.best_score_pct, 1),
            "attempts_count": mp.attempts_count,
            "is_passed": mp.is_passed,
        }
        for idx, (mp, u) in enumerate(rows, start=1)
    ]


def get_subject_completion_leaderboard(subject_id: int, limit: int = 50) -> list[dict]:
    required_modules = Module.query.filter_by(
        subject_id=subject_id, is_required=True, status="published"
    ).all()
    if not required_modules:
        return []

    req_ids = [m.id for m in required_modules]
    progresses = ModuleProgress.query.filter(
        ModuleProgress.subject_id == subject_id,
        ModuleProgress.module_id.in_(req_ids),
        ModuleProgress.is_passed.is_(True),
    ).all()

    by_user: dict[int, list[ModuleProgress]] = {}
    for mp in progresses:
        by_user.setdefault(mp.user_id, []).append(mp)

    entries = []
    for uid, mps in by_user.items():
        if len(mps) < len(req_ids):
            continue  # Must pass EVERY required module to qualify!
        user = db.session.get(User, uid)
        if not user:
            continue
        avg_score = round(sum(mp.best_score_pct for mp in mps) / len(req_ids), 1)
        latest_pass = max((mp.passed_at for mp in mps if mp.passed_at), default=None)
        entries.append(
            {
                "user_id": user.id,
                "username": user.username,
                "normalized_score": avg_score,
                "modules_passed": len(mps),
                "completed_at": latest_pass,
            }
        )

    entries.sort(key=lambda e: (-e["normalized_score"], e["username"].lower()))
    for idx, entry in enumerate(entries[:limit], start=1):
        entry["rank"] = idx
    return entries[:limit]


def get_personal_bests(user_id: int) -> dict:
    attempts = QuizAttempt.query.filter_by(user_id=user_id, status="submitted").all()
    best_score = max((round(a.accuracy_pct, 1) for a in attempts), default=0.0)
    timed = [a.time_taken_seconds for a in attempts if a.time_taken_seconds and a.time_taken_seconds > 0]
    fastest_sec = min(timed) if timed else None

    # Strongest topic from AttemptItem snapshots (min 2 answered items)
    items = (
        db.session.query(AttemptItem)
        .join(QuizAttempt, QuizAttempt.id == AttemptItem.attempt_id)
        .filter(QuizAttempt.user_id == user_id, QuizAttempt.status == "submitted")
        .all()
    )
    topic_stats: dict[str, list[int]] = {}
    for item in items:
        topic = (item.question_snapshot or {}).get("topic") or "General"
        topic_stats.setdefault(topic, [0, 0])
        topic_stats[topic][1] += 1
        if item.is_correct:
            topic_stats[topic][0] += 1

    strongest_topic = None
    strongest_pct = 0.0
    for topic, (right, total) in topic_stats.items():
        if total >= 2:
            pct = round((right / total) * 100, 1)
            if pct > strongest_pct:
                strongest_pct = pct
                strongest_topic = topic

    return {
        "best_score": best_score,
        "fastest_sec": fastest_sec,
        "strongest_topic": strongest_topic,
        "strongest_pct": strongest_pct,
        "total_quizzes": len(attempts),
    }


def get_achievement_dashboard_data(user_id: int) -> dict:
    user = db.session.get(User, user_id)
    all_achievements = Achievement.query.order_by(Achievement.category.asc(), Achievement.id.asc()).all()
    unlocked_map = {
        ua.achievement_id: ua.unlocked_at
        for ua in UserAchievement.query.filter_by(user_id=user_id).all()
    }
    mastery_pct = _calculate_syllabus_mastery(user_id)
    submitted_count = QuizAttempt.query.filter_by(user_id=user_id, status="submitted").count()

    earned = []
    locked = []
    for ach in all_achievements:
        entry = {
            "id": ach.id,
            "code": ach.code,
            "name": ach.name,
            "description": ach.description,
            "category": ach.category,
            "icon": ach.icon,
            "unlocked_at": unlocked_map.get(ach.id),
        }
        if ach.id in unlocked_map:
            earned.append(entry)
        else:
            locked.append(entry)

    return {
        "earned": earned,
        "locked": locked,
        "total": len(all_achievements),
        "mastery_pct": mastery_pct,
        "streak": user.current_streak if user else 0,
        "longest_streak": user.longest_streak if user else 0,
        "submitted_count": submitted_count,
        "personal_bests": get_personal_bests(user_id),
    }


# ---------------------------------------------------------------------------
# 4. Custom Quiz Collections
# ---------------------------------------------------------------------------

def count_matching_questions(module_ids: list[int], topic_filters=None, difficulty_filter=None) -> int:
    if not module_ids:
        return 0
    query = Question.query.filter(
        Question.module_id.in_(module_ids),
        Question.status == "published",
    )
    if topic_filters:
        query = query.filter(Question.topic.in_(topic_filters))
    if difficulty_filter in ("easy", "medium", "hard"):
        query = query.filter(Question.difficulty == difficulty_filter)
    return query.count()


def create_custom_collection_attempt(user_id: int, collection: CustomQuizCollection) -> QuizAttempt | None:
    module_ids = collection.module_ids or []
    if not module_ids:
        return None

    query = Question.query.filter(
        Question.module_id.in_(module_ids),
        Question.status == "published",
    )
    if collection.topic_filters:
        query = query.filter(Question.topic.in_(collection.topic_filters))
    if collection.difficulty_filter in ("easy", "medium", "hard"):
        query = query.filter(Question.difficulty == collection.difficulty_filter)

    questions = query.all()
    if not questions:
        return None

    random.shuffle(questions)
    selected = questions[: max(1, min(collection.question_count or 10, len(questions)))]
    max_score = sum(float(q.marks or 1.0) for q in selected)

    attempt = QuizAttempt(
        user_id=user_id,
        quiz_id=None,
        collection_id=collection.id,
        source_type="custom_collection",
        is_competitive=False,
        status="in_progress",
        max_score=max_score,
    )
    db.session.add(attempt)
    db.session.flush()

    for idx, q in enumerate(selected, start=1):
        db.session.add(
            AttemptItem(
                attempt_id=attempt.id,
                question_id=q.id,
                display_order=idx,
                question_version=q.version,
                question_snapshot=q.to_snapshot(),
            )
        )

    db.session.commit()
    return attempt


# ---------------------------------------------------------------------------
# 5. Friends System & Import Module/Subject/Collection from Friend
# ---------------------------------------------------------------------------

def get_friendship_between(user_a_id: int, user_b_id: int) -> Friendship | None:
    return Friendship.query.filter(
        or_(
            (Friendship.requester_id == user_a_id) & (Friendship.receiver_id == user_b_id),
            (Friendship.requester_id == user_b_id) & (Friendship.receiver_id == user_a_id),
        )
    ).first()


def are_friends(user_a_id: int, user_b_id: int) -> bool:
    if user_a_id == user_b_id:
        return True
    fr = get_friendship_between(user_a_id, user_b_id)
    return bool(fr and fr.status == "accepted")


def get_friends_overview(user_id: int) -> dict:
    friendships = Friendship.query.filter(
        or_(Friendship.requester_id == user_id, Friendship.receiver_id == user_id)
    ).all()

    accepted = []
    incoming = []
    outgoing = []

    for fr in friendships:
        other_id = fr.receiver_id if fr.requester_id == user_id else fr.requester_id
        other = db.session.get(User, other_id)
        if not other:
            continue
        passed_modules = ModuleProgress.query.filter_by(user_id=other.id, is_passed=True).count()
        entry = {
            "friendship_id": fr.id,
            "user": other,
            "passed_modules": passed_modules,
            "created_at": fr.created_at,
        }
        if fr.status == "accepted":
            accepted.append(entry)
        elif fr.status == "pending":
            if fr.receiver_id == user_id:
                incoming.append(entry)
            else:
                outgoing.append(entry)

    accepted.sort(key=lambda x: (-x["user"].total_points, x["user"].username.lower()))
    return {"accepted": accepted, "incoming": incoming, "outgoing": outgoing}


def get_user_friend_stats(user_id: int) -> dict:
    user = db.session.get(User, user_id)
    subjects = Subject.query.filter_by(status="published").order_by(Subject.name.asc()).all()
    progress_rows = ModuleProgress.query.filter_by(user_id=user_id).all()
    progress_by_module = {mp.module_id: mp for mp in progress_rows}

    subject_cards = []
    completed_subjects_count = 0
    total_modules_passed = 0

    for subject in subjects:
        modules = Module.query.filter_by(subject_id=subject.id, status="published").order_by(Module.display_order).all()
        if not modules:
            continue
        mod_list = []
        req_count = 0
        req_passed = 0
        user_touched_subject = False

        for mod in modules:
            mp = progress_by_module.get(mod.id)
            if mp:
                user_touched_subject = True
            is_passed = bool(mp and mp.is_passed)
            if is_passed:
                total_modules_passed += 1
            if mod.is_required:
                req_count += 1
                if is_passed:
                    req_passed += 1
            mod_list.append(
                {
                    "id": mod.id,
                    "name": mod.name,
                    "is_required": mod.is_required,
                    "pass_threshold": mod.pass_threshold,
                    "best_score_pct": round(mp.best_score_pct, 1) if mp else None,
                    "attempts_count": mp.attempts_count if mp else 0,
                    "is_passed": is_passed,
                }
            )

        is_subject_completed = req_count > 0 and req_passed == req_count
        if is_subject_completed:
            completed_subjects_count += 1

        subject_cards.append(
            {
                "id": subject.id,
                "name": subject.name,
                "description": subject.description,
                "modules": mod_list,
                "req_count": req_count,
                "req_passed": req_passed,
                "is_completed": is_subject_completed,
                "started": user_touched_subject,
            }
        )

    # Recent quiz marks (last 10 submitted attempts)
    recent_attempts = (
        QuizAttempt.query.filter_by(user_id=user_id, status="submitted")
        .order_by(QuizAttempt.submitted_at.desc())
        .limit(10)
        .all()
    )
    quiz_map = {
        q.id: q.title
        for q in Quiz.query.filter(Quiz.id.in_([a.quiz_id for a in recent_attempts if a.quiz_id])).all()
    } if any(a.quiz_id for a in recent_attempts) else {}

    recent_marks = [
        {
            "attempt_id": a.id,
            "title": quiz_map.get(a.quiz_id) or a.source_type.replace("_", " ").title(),
            "source_type": a.source_type,
            "score": round(a.score, 1),
            "max_score": round(a.max_score, 1),
            "accuracy_pct": round(a.accuracy_pct, 1),
            "submitted_at": a.submitted_at,
        }
        for a in recent_attempts
    ]

    badges = (
        db.session.query(Achievement)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .filter(UserAchievement.user_id == user_id)
        .order_by(UserAchievement.unlocked_at.desc())
        .all()
    )

    collections = (
        CustomQuizCollection.query.filter_by(user_id=user_id)
        .order_by(CustomQuizCollection.created_at.desc())
        .all()
    )

    return {
        "user": user,
        "subjects": subject_cards,
        "completed_subjects_count": completed_subjects_count,
        "total_modules_passed": total_modules_passed,
        "mastery_pct": _calculate_syllabus_mastery(user_id),
        "recent_marks": recent_marks,
        "badges": badges,
        "collections": collections,
        "personal_bests": get_personal_bests(user_id),
    }


def import_from_friend(viewer_id: int, friend_id: int, kind: str, target_id: int) -> tuple[CustomQuizCollection | None, bool, str]:
    """
    Clone a friend's module, subject, or custom collection into the viewer's own
    CustomQuizCollection (never duplicates official Subject/Module rows!).
    Returns (collection, created_bool, message).
    """
    if not are_friends(viewer_id, friend_id):
        return None, False, "You must be accepted friends to import their study sets."

    friend = db.session.get(User, friend_id)
    if not friend:
        return None, False, "Friend account not found."

    if kind == "module":
        module = db.session.get(Module, target_id)
        if not module or module.status != "published":
            return None, False, "Module not found."
        name = f"{module.name} (from {friend.username})"
        module_ids = [module.id]
        subject_id = module.subject_id
        exam_id = None
        topic_filters = None
        difficulty_filter = None
        q_count = 10

    elif kind == "subject":
        subject = db.session.get(Subject, target_id)
        if not subject or subject.status != "published":
            return None, False, "Subject not found."
        modules = Module.query.filter_by(subject_id=subject.id, status="published").all()
        if not modules:
            return None, False, "This subject has no published modules yet."
        name = f"{subject.name} (from {friend.username})"
        module_ids = [m.id for m in modules]
        subject_id = subject.id
        exam_id = subject.exam_id
        topic_filters = None
        difficulty_filter = None
        q_count = min(20, max(10, len(modules) * 5))

    elif kind == "collection":
        source_col = db.session.get(CustomQuizCollection, target_id)
        if not source_col or source_col.user_id != friend_id:
            return None, False, "Custom collection not found."
        name = f"{source_col.name} (from {friend.username})"
        module_ids = list(source_col.module_ids or [])
        subject_id = source_col.subject_id
        exam_id = source_col.exam_id
        topic_filters = list(source_col.topic_filters) if source_col.topic_filters else None
        difficulty_filter = source_col.difficulty_filter
        q_count = source_col.question_count

    else:
        return None, False, "Invalid import type."

    # Avoid exact duplicate imports from the same friend
    existing = CustomQuizCollection.query.filter_by(user_id=viewer_id, name=name).first()
    if existing:
        return existing, False, f"'{name}' is already in your Custom Sets."

    new_col = CustomQuizCollection(
        user_id=viewer_id,
        subject_id=subject_id,
        exam_id=exam_id,
        name=name[:120],
        module_ids=module_ids,
        topic_filters=topic_filters,
        difficulty_filter=difficulty_filter,
        question_count=q_count,
        source_friend_id=friend_id,
    )
    db.session.add(new_col)
    db.session.commit()
    return new_col, True, f"Imported '{new_col.name}' into your Custom Sets!"
