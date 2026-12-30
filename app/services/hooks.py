"""
ONE shared integration hook — called whenever ANY quiz attempt is submitted
(Member 2 solo quiz submit OR Member 3 live session end).
"""


def on_attempt_completed(attempt_id: int) -> dict:
    from app.services.scoring import update_mistake_notebook, update_revision_schedule
    from app.services.community import (
        award_quiz_points,
        evaluate_achievements,
        update_module_progress,
        update_user_streak,
    )

    # Member 2 handlers
    update_mistake_notebook(attempt_id)
    update_revision_schedule(attempt_id)

    # Member 3 handlers
    update_module_progress(attempt_id)
    points_awarded = award_quiz_points(attempt_id)
    update_user_streak(attempt_id)
    new_achievements = evaluate_achievements(attempt_id)

    return {
        "points_awarded": points_awarded,
        "new_achievements": new_achievements,
    }
