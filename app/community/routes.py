"""
Member 3 Blueprint routes:
  - Friends List, Requests, Friend Progress Profile & Import Module/Subject/Collection
  - Custom Quiz Collections CRUD & Launch Redirect (to Member 2's /quiz/attempt/<id>)
  - Leaderboards (Global Hall of Fame, Module Leaderboards, Subject Completion Leaderboard)
  - Achievements Dashboard & Recent Unlock Toast JSON
"""
from flask import Blueprint, abort, flash, jsonify, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app import db
from app.models import (
    Achievement,
    CustomQuizCollection,
    Friendship,
    Module,
    Subject,
    User,
    UserAchievement,
    utcnow,
)
from app.services.community import (
    are_friends,
    count_matching_questions,
    create_custom_collection_attempt,
    get_achievement_dashboard_data,
    get_friends_overview,
    get_friendship_between,
    get_global_leaderboard,
    get_module_leaderboard,
    get_subject_completion_leaderboard,
    get_user_friend_stats,
    import_from_friend,
)

community_bp = Blueprint("community", __name__)


# ---------------------------------------------------------------------------
# 1. Custom Quiz Collections (/collections/*)
# ---------------------------------------------------------------------------

def _collection_form_context():
    subjects = Subject.query.filter_by(status="published").order_by(Subject.name.asc()).all()
    modules = (
        Module.query.filter_by(status="published")
        .order_by(Module.subject_id.asc(), Module.display_order.asc())
        .all()
    )
    grouped_subjects = []
    for subj in subjects:
        subj_mods = []
        for mod in modules:
            if mod.subject_id == subj.id:
                subj_mods.append(
                    {
                        "module": mod,
                        "question_count": count_matching_questions([mod.id]),
                    }
                )
        if subj_mods:
            grouped_subjects.append({"subject": subj, "modules": subj_mods})
    return subjects, modules, grouped_subjects


@community_bp.route("/collections")
@login_required
def collections_home():
    collections = (
        CustomQuizCollection.query.filter_by(user_id=current_user.id)
        .order_by(CustomQuizCollection.created_at.desc())
        .all()
    )
    all_modules = {m.id: m for m in Module.query.all()}
    all_subjects = {s.id: s.name for s in Subject.query.all()}
    friend_ids = {c.source_friend_id for c in collections if c.source_friend_id}
    friend_names = (
        {u.id: u.username for u in User.query.filter(User.id.in_(friend_ids)).all()}
        if friend_ids
        else {}
    )

    grouped_collections: dict[str, list[dict]] = {}
    for c in collections:
        subject_name = all_subjects.get(c.subject_id, "Mixed Subjects")
        # Group selected modules under their parent subject so multi-subject sets stay crystal clear
        mods_by_subject: dict[str, list[str]] = {}
        for mid in (c.module_ids or []):
            mod = all_modules.get(mid)
            if mod:
                sname = all_subjects.get(mod.subject_id, "Other")
                mods_by_subject.setdefault(sname, []).append(mod.name)
            else:
                mods_by_subject.setdefault("Other", []).append(f"Module #{mid}")

        matching = count_matching_questions(c.module_ids or [], c.topic_filters, c.difficulty_filter)
        entry = {
            "collection": c,
            "subject_name": subject_name,
            "mods_by_subject": mods_by_subject,
            "matching_count": matching,
            "imported_from": friend_names.get(c.source_friend_id),
        }
        grouped_collections.setdefault(subject_name, []).append(entry)

    # Sort subject groups alphabetically, keeping "Mixed Subjects" last
    ordered_groups = sorted(
        grouped_collections.items(),
        key=lambda kv: (kv[0] == "Mixed Subjects", kv[0].lower()),
    )
    return render_template(
        "community/collections.html",
        grouped_collections=ordered_groups,
        total_collections=len(collections),
    )


@community_bp.route("/collections/create", methods=["GET", "POST"])
@login_required
def collection_create():
    subjects, modules, grouped_subjects = _collection_form_context()

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        subject_id = request.form.get("subject_id", type=int)
        raw_module_ids = request.form.getlist("module_ids")
        module_ids = sorted({int(mid) for mid in raw_module_ids if mid.isdigit()})
        topic_raw = (request.form.get("topic_filters") or "").strip()
        topic_filters = [t.strip() for t in topic_raw.split(",") if t.strip()] or None
        difficulty = (request.form.get("difficulty_filter") or "").strip().lower() or None
        if difficulty not in ("easy", "medium", "hard"):
            difficulty = None
        question_count = max(1, min(50, request.form.get("question_count", type=int) or 10))

        if not name:
            flash("Please give your custom set a name.", "danger")
        elif not module_ids:
            flash("Please select at least one module.", "danger")
        else:
            col = CustomQuizCollection(
                user_id=current_user.id,
                subject_id=subject_id,
                name=name[:120],
                module_ids=module_ids,
                topic_filters=topic_filters,
                difficulty_filter=difficulty,
                question_count=question_count,
            )
            db.session.add(col)
            db.session.commit()
            flash(f"Created custom set '{col.name}'.", "success")
            return redirect(url_for("community.collections_home"))

    return render_template(
        "community/collection_form.html",
        collection=None,
        subjects=subjects,
        grouped_subjects=grouped_subjects,
        form_action=url_for("community.collection_create"),
        page_title="Create Custom Quiz Set",
    )


@community_bp.route("/collections/<int:collection_id>/edit", methods=["GET", "POST"])
@login_required
def collection_edit(collection_id):
    col = db.session.get(CustomQuizCollection, collection_id)
    if not col:
        abort(404)
    if col.user_id != current_user.id:
        abort(403)

    subjects, modules, grouped_subjects = _collection_form_context()

    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        subject_id = request.form.get("subject_id", type=int)
        raw_module_ids = request.form.getlist("module_ids")
        module_ids = sorted({int(mid) for mid in raw_module_ids if mid.isdigit()})
        topic_raw = (request.form.get("topic_filters") or "").strip()
        topic_filters = [t.strip() for t in topic_raw.split(",") if t.strip()] or None
        difficulty = (request.form.get("difficulty_filter") or "").strip().lower() or None
        if difficulty not in ("easy", "medium", "hard"):
            difficulty = None
        question_count = max(1, min(50, request.form.get("question_count", type=int) or 10))

        if not name:
            flash("Collection name cannot be empty.", "danger")
        elif not module_ids:
            flash("Select at least one module.", "danger")
        else:
            col.name = name[:120]
            col.subject_id = subject_id
            col.module_ids = module_ids
            col.topic_filters = topic_filters
            col.difficulty_filter = difficulty
            col.question_count = question_count
            db.session.commit()
            flash(f"Updated '{col.name}'.", "success")
            return redirect(url_for("community.collections_home"))

    return render_template(
        "community/collection_form.html",
        collection=col,
        subjects=subjects,
        grouped_subjects=grouped_subjects,
        form_action=url_for("community.collection_edit", collection_id=col.id),
        page_title=f"Edit '{col.name}'",
    )


@community_bp.route("/collections/<int:collection_id>/delete", methods=["POST"])
@login_required
def collection_delete(collection_id):
    col = db.session.get(CustomQuizCollection, collection_id)
    if not col:
        abort(404)
    if col.user_id != current_user.id:
        abort(403)
    db.session.delete(col)
    db.session.commit()
    flash("Custom set deleted.", "info")
    return redirect(url_for("community.collections_home"))


@community_bp.route("/collections/<int:collection_id>/start", methods=["POST"])
@login_required
def collection_start(collection_id):
    col = db.session.get(CustomQuizCollection, collection_id)
    if not col:
        abort(404)
    if col.user_id != current_user.id:
        abort(403)

    attempt = create_custom_collection_attempt(current_user.id, col)
    if not attempt:
        flash("No published questions match this custom set yet. Ask an admin to publish questions first.", "warning")
        return redirect(url_for("community.collections_home"))

    # Hands off cleanly to Member 2's solo quiz runner
    return redirect(f"/quiz/attempt/{attempt.id}")


# ---------------------------------------------------------------------------
# 2. Friends List, Requests, Comparison & Import (/friends/*)
# ---------------------------------------------------------------------------

@community_bp.route("/friends")
@login_required
def friends_home():
    overview = get_friends_overview(current_user.id)
    query = (request.args.get("q") or "").strip()

    search_results = []
    if query:
        users = (
            User.query.filter(
                User.id != current_user.id,
                User.role == "student",
                (User.username.ilike(f"%{query}%")) | (User.email.ilike(f"%{query}%")),
            )
            .order_by(User.username.asc())
            .limit(20)
            .all()
        )
        for u in users:
            fr = get_friendship_between(current_user.id, u.id)
            search_results.append({"user": u, "friendship": fr})

    return render_template(
        "community/friends.html",
        overview=overview,
        query=query,
        search_results=search_results,
    )


@community_bp.route("/friends/request/<int:user_id>", methods=["POST"])
@login_required
def friend_request(user_id):
    if user_id == current_user.id:
        flash("You cannot add yourself as a friend.", "warning")
        return redirect(url_for("community.friends_home"))

    target = db.session.get(User, user_id)
    if not target:
        abort(404)

    existing = get_friendship_between(current_user.id, user_id)
    if existing:
        if existing.status == "accepted":
            flash(f"You and {target.username} are already friends.", "info")
        elif existing.status == "pending":
            flash("A friend request already exists between you two.", "info")
        else:
            existing.requester_id = current_user.id
            existing.receiver_id = user_id
            existing.status = "pending"
            existing.responded_at = None
            db.session.commit()
            flash(f"Friend request re-sent to {target.username}.", "success")
    else:
        db.session.add(
            Friendship(requester_id=current_user.id, receiver_id=user_id, status="pending")
        )
        db.session.commit()
        flash(f"Friend request sent to {target.username}!", "success")

    return redirect(url_for("community.friends_home"))


@community_bp.route("/friends/respond/<int:friendship_id>", methods=["POST"])
@login_required
def friend_respond(friendship_id):
    fr = db.session.get(Friendship, friendship_id)
    if not fr:
        abort(404)
    if fr.receiver_id != current_user.id:
        abort(403)

    action = (request.form.get("action") or "").strip().lower()
    if action == "accept":
        fr.status = "accepted"
        fr.responded_at = utcnow()
        db.session.commit()
        flash("Friend request accepted!", "success")
    elif action == "decline":
        fr.status = "declined"
        fr.responded_at = utcnow()
        db.session.commit()
        flash("Friend request declined.", "info")
    else:
        flash("Invalid action.", "danger")

    return redirect(url_for("community.friends_home"))


@community_bp.route("/friends/remove/<int:friendship_id>", methods=["POST"])
@login_required
def friend_remove(friendship_id):
    fr = db.session.get(Friendship, friendship_id)
    if not fr:
        abort(404)
    if current_user.id not in (fr.requester_id, fr.receiver_id):
        abort(403)
    db.session.delete(fr)
    db.session.commit()
    flash("Friend removed.", "info")
    return redirect(url_for("community.friends_home"))


@community_bp.route("/friends/<int:friend_id>")
@login_required
def friend_profile(friend_id):
    friend = db.session.get(User, friend_id)
    if not friend:
        abort(404)

    if friend_id != current_user.id and not are_friends(current_user.id, friend_id):
        flash("You can only view detailed marks and modules of accepted friends.", "warning")
        return redirect(url_for("community.friends_home"))

    friend_stats = get_user_friend_stats(friend_id)
    my_stats = get_user_friend_stats(current_user.id)

    # Prepare Chart.js side-by-side labels/values for published modules
    chart_labels = []
    my_scores = []
    friend_scores = []

    my_mod_scores = {}
    for subj in my_stats["subjects"]:
        for m in subj["modules"]:
            my_mod_scores[m["id"]] = m["best_score_pct"] or 0.0

    for subj in friend_stats["subjects"]:
        for m in subj["modules"]:
            chart_labels.append(m["name"])
            my_scores.append(my_mod_scores.get(m["id"], 0.0))
            friend_scores.append(m["best_score_pct"] or 0.0)

    return render_template(
        "community/friend_profile.html",
        friend=friend,
        friend_stats=friend_stats,
        my_stats=my_stats,
        chart_labels=chart_labels,
        my_scores=my_scores,
        friend_scores=friend_scores,
        is_self=(friend_id == current_user.id),
    )


@community_bp.route("/friends/<int:friend_id>/import", methods=["POST"])
@login_required
def friend_import(friend_id):
    kind = (request.form.get("kind") or "").strip().lower()
    target_id = request.form.get("target_id", type=int)

    if not target_id or kind not in ("module", "subject", "collection"):
        flash("Invalid import request.", "danger")
        return redirect(url_for("community.friend_profile", friend_id=friend_id))

    _col, created, msg = import_from_friend(current_user.id, friend_id, kind, target_id)
    flash(msg, "success" if created else "info")
    return redirect(url_for("community.collections_home") if created else url_for("community.friend_profile", friend_id=friend_id))


# ---------------------------------------------------------------------------
# 3. Leaderboards (/leaderboards)
# ---------------------------------------------------------------------------

@community_bp.route("/leaderboards")
@login_required
def leaderboards_home():
    tab = request.args.get("tab", "global")
    subjects = Subject.query.filter_by(status="published").order_by(Subject.name.asc()).all()
    modules = Module.query.filter_by(status="published").order_by(Module.subject_id.asc(), Module.display_order.asc()).all()

    selected_module_id = request.args.get("module_id", type=int) or (modules[0].id if modules else None)
    selected_subject_id = request.args.get("subject_id", type=int) or (subjects[0].id if subjects else None)

    global_rows = get_global_leaderboard()
    module_rows = get_module_leaderboard(selected_module_id) if selected_module_id else []
    subject_rows = get_subject_completion_leaderboard(selected_subject_id) if selected_subject_id else []

    return render_template(
        "community/leaderboards.html",
        tab=tab,
        subjects=subjects,
        modules=modules,
        selected_module_id=selected_module_id,
        selected_subject_id=selected_subject_id,
        global_rows=global_rows,
        module_rows=module_rows,
        subject_rows=subject_rows,
    )


# ---------------------------------------------------------------------------
# 4. Achievements & Streaks (/achievements)
# ---------------------------------------------------------------------------

@community_bp.route("/achievements")
@login_required
def achievements_home():
    data = get_achievement_dashboard_data(current_user.id)
    return render_template("community/achievements.html", data=data)


@community_bp.route("/achievements/recent.json")
@login_required
def achievements_recent():
    rows = (
        db.session.query(Achievement, UserAchievement.unlocked_at)
        .join(UserAchievement, UserAchievement.achievement_id == Achievement.id)
        .filter(UserAchievement.user_id == current_user.id)
        .order_by(UserAchievement.unlocked_at.desc())
        .limit(5)
        .all()
    )
    return jsonify(
        [
            {
                "code": ach.code,
                "name": ach.name,
                "description": ach.description,
                "icon": ach.icon,
                "unlocked_at": unlocked_at.isoformat() if unlocked_at else None,
            }
            for ach, unlocked_at in rows
        ]
    )
