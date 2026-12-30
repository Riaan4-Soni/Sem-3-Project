# Shared Project Rulebook & Team Orders
**Adaptive Academic Assessment & Exam Preparation Platform** *(2nd-Year Friendly, \$0 Edition)*

> **How to use this file:**
> 1. Save this file in the repo as `docs/RULEBOOK.md`.
> 2. Read **PART A** (everything you MUST build now for the demo).
> 3. **Ignore PART B (Future Scope)** while coding—those features are **not** in this demo and AI assistants must **not** build them.
> 4. When coding with an AI assistant, paste **this entire file + your Copy-Paste AI Prompt** so all 3 parts fit together with zero conflicts.

---

# PART A — MUST BUILD NOW (Current Demo Scope)

**In scope right now:** Sections **A** *(including GUI Question Builder `/admin/questions/new`)*, **B**, **D**, **E**, **G**, **H**, **I**, **K**, **L**, **M**, **N**, **O**, plus **Friends System & Import Module/Subject/Collection** (replacing Live Rooms for this demo).
**Deferred to Part B (do NOT build now):** Section **C** (Live Quiz Rooms + optional room chat), Section **J** (GenAI/LLM explanations), Section **F** (Adaptive Quiz System), and other post-demo enhancements.

---

## 0. Hard Rules (For Humans & AI Assistants)

- **Budget is \$0.** Free/open-source tools only. No paid APIs, Redis, Celery, S3, or Docker Swarm.
- **No GenAI / LLMs in this demo.** Do **not** add Gemini, Groq, OpenAI, API keys, or AI fallback wrappers (moved to **PART B — Future Scope**). Stored DB explanations + optional `source` / `review_link` (e.g., a YouTube link or article URL) handle learning references.
- **Database:** **Neon Free PostgreSQL** (never expires or deletes idle data).
  - **Do NOT use Render's built-in Free Postgres** (it deletes itself after 30 days).
  - Always set:
    ```python
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "pool_recycle": 300}
    ```
  - Use `db.JSON` (not Postgres-only `JSONB`).
- **Hosting:** **Render Free Web Service** (standard Gunicorn — zero WebSocket/Socket.IO headaches!).
  - **No pinging bot / no `/health` route needed.** Letting it sleep protects your free hours. Just open the site URL **2 minutes before your demo** to wake it up.
  - Local run (Windows/Mac/Linux): `python run.py`.
  - Render Start Command: `gunicorn "run:app"` (Python **3.11** via `.python-version`).
  - Ephemeral disk: **never save user uploads/exports permanently to disk** on Render. Generate downloadable JSON/TXT files **in memory** (`io.StringIO` / `io.BytesIO` + `send_file()`).
- **Keep code simple (no unnecessary enterprise tools):**
  - **No Alembic migrations** → use `db.create_all()` + `seed.py`.
  - **No WTForms classes** → plain HTML `<form>` tags + `CSRFProtect(app)` (`<input type="hidden" name="csrf_token" value="{{ csrf_token() }}">`).
  - **No `slug` columns** → integer IDs in URLs (`/exams/1`, `/subjects/2`, `/live/AB12CD`).
  - **No UUID idempotency keys** → check `if attempt.status != "in_progress": return redirect(...)`.
- **Security rules:**
  - Never send `correct_answer` or `explanation` to the browser before submission (or before a live question closes).
  - Hash passwords with `werkzeug.security`.
  - Check roles (`student`, `uploader`, `admin`) on all admin/uploader routes.
  - Store all timestamps in UTC (`datetime.now(timezone.utc)`). Use `ZoneInfo("Asia/Kolkata")` only for daily streak calendar-day logic and display.
- **Stay in your lane:** Edit **only your own folders**. Do not rename shared tables, columns, class names, routes, or Socket.IO events without telling the other 2 teammates first.
- **Rule for AI assistants:** Do **not** add extra frameworks, tables, AI/LLM features, or ask clarifying questions about choices already locked in this file.

---

## 1. Accounts, Local Setup & Git Workflow

### Free Accounts (No Credit Card Anywhere)
- **All 3 members:** **GitHub** account (add everyone as collaborators on 1 repo).
- **1 teammate attending the demo:** **Neon** (free Postgres) + **Render** (free web service) — sign in with GitHub in 1 click. *(Share dashboard access or keep a private backup of `.env`—never commit `.env` to GitHub!)*

### Tech Stack & `requirements.txt`
Pin exact `==` versions before the demo month so future redeploys never break:
`Flask`, `Flask-SQLAlchemy`, `Flask-Login`, `Flask-WTF`, `psycopg2-binary`, `python-dotenv`, `tzdata`, `gunicorn`

Frontend via CDN in `base.html` (no Node/React build step):
- Bootstrap 5.3 CSS + JS
- Bootstrap Icons
- Chart.js 4.x

### `.env.example` (Shared)
```env
SECRET_KEY=change-this-to-a-random-string
DATABASE_URL=postgresql://user:pass@host/db?sslmode=require
```
*(In `app/config.py`, replace `postgres://` with `postgresql://` if present.)*

### Running Locally (Windows PowerShell)
```powershell
git clone <repo-url>
cd <repo-folder>
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env   # paste your Neon DATABASE_URL
python seed.py
python run.py            # opens http://127.0.0.1:5000
```

### Git Branch Rules (Avoid Merge Conflicts)
1. **Main rule:** Nobody pushes unfinished code straight to `main`.
2. Create your branch: `git checkout -b member1` / `member2` / `member3`.
3. Only edit the files listed under your **Member Orders** below.
4. Commit often, push to GitHub, open a Pull Request → merge into `main`.
5. Run `git pull origin main` after a teammate merges so you stay in sync.

---

## 2. Folder Structure & How All Files Connect

Think of **`app/__init__.py`** as a power strip. It plugs in **4 Blueprints** (one shared + one per member):

```text
project_root/
├── run.py                  # Starts Flask-SocketIO (gunicorn target on Render)
├── seed.py                 # Creates demo users, exam, subject, modules, 40 questions, 14 achievements
├── requirements.txt        # Pinned == versions
├── .python-version         # 3.11.9
├── .env.example
├── docs/
│   └── RULEBOOK.md         # This file
└── app/
    ├── __init__.py         # Shared: create_app(), db, login_manager, csrf, socketio, db.create_all()
    ├── config.py           # Shared: reads SECRET_KEY and DATABASE_URL
    ├── models/
    │   ├── __init__.py     # Shared: imports & re-exports ALL 21 models
    │   ├── core.py         # Shared + M1 (8 tables)
    │   ├── learning.py     # M2 (6 tables)
    │   └── live.py         # M3 (7 tables)
    ├── services/
    │   ├── hooks.py        # Shared: ONE function on_attempt_completed(attempt_id)
    │   ├── importer.py     # M1: dict/JSON validation, dup check, JSON/TXT export
    │   ├── scoring.py      # M2: grading, mistakes, spaced rep, priority, readiness
    │   └── community.py    # M3: leaderboards, module pass, streaks, achievements, live scoring
    ├── auth/               # Shared  — /auth/*
    ├── admin/              # M1      — /admin/* and /exams/*
    ├── learning/           # M2      — /quiz/*, /revision/*, /deadline/*
    ├── community/          # M3      — /live/*, /collections/*, /leaderboards/*, /achievements/*
    ├── templates/
    │   ├── base.html       # Shared navbar + flash + toast container + Jinja blocks
    │   ├── auth/           # Shared
    │   ├── admin/          # M1 (also exams/ inside or alongside)
    │   ├── learning/       # M2
    │   └── community/      # M3
    └── static/
        ├── css/main.css    # Shared
        └── js/             # admin/, learning/, community/
```

### Shared Contracts (Everyone Must Follow Exactly)

1. **`app/templates/base.html` Jinja blocks:**
   - `{% block title %}Adaptive Prep{% endblock %}`
   - `{% block head %}{% endblock %}` *(for extra CSS/scripts)*
   - `{% block content %}{% endblock %}`
   - `{% block scripts %}{% endblock %}` *(for Chart.js / Socket.IO JS)*
   - Navbar links (hide admin link unless `current_user.role in ('admin', 'uploader')`):
     - `Exams` → `/exams` (**M1**)
     - `Quiz` → `/quiz` (**M2**)
     - `Revision` → `/revision` (**M2**)
     - `Deadline Guard` → `/deadline` (**M2**)
     - `Live Rooms` → `/live` (**M3**)
     - `Custom Sets` → `/collections` (**M3**)
     - `Leaderboards` → `/leaderboards` (**M3**)
     - `Achievements` → `/achievements` (**M3**)
     - `Admin` → `/admin` (**M1**, admin/uploader only)

2. **Demo Accounts Created by `seed.py` (Idempotent — safe to re-run):**
   - Admin: `admin@demo.com` / `Admin@123` (`role='admin'`)
   - Uploader: `uploader@demo.com` / `Upload@123` (`role='uploader'`)
   - Student 1: `student1@demo.com` / `Student@123` (`role='student'`)
   - Student 2: `student2@demo.com` / `Student@123` (`role='student'`) *(so you can test 2-player live rooms right away!)*
   - 1 Exam: `GATE CS`
   - 1 Subject: `Full Stack Development` with 4 required modules: `HTML`, `CSS`, `JavaScript`, `Flask` (`pass_threshold=60.0`)
   - ~40 realistic MCQs (10 per module), 4 published official module quizzes (`quiz_type='official'`, `is_competitive=True`)
   - 14 standard `Achievement` records (listed in Section 3.3)

3. **Shared Role Decorator (`app/auth/decorators.py`):**
   ```python
   # Usage: @login_required + @role_required("admin") or @role_required("admin", "uploader")
   def role_required(*roles): ...
   ```

---

## 3. Exact Database Schema (21 Tables — Single Source of Truth)

Always import from `app.models` (e.g., `from app.models import User, Question, QuizAttempt`).

### 3.1 `app/models/core.py` (Shared + M1 — 8 tables)

| Class | Table | Columns |
| :--- | :--- | :--- |
| **`User`** | `users` | `id` (PK), `username` (str(50), unique), `email` (str(120), unique), `password_hash` (str(255)), `role` (`'student' \| 'uploader' \| 'admin'`), `current_streak` (Int, default `0`), `longest_streak` (Int, default `0`), `last_study_date` (Date, nullable), `total_points` (Int, default `0`), `created_at` (DateTime UTC) |
| **`Exam`** | `exams` | `id` (PK), `name` (str(120)), `description` (Text), `syllabus_text` (Text), `exam_format` (Text), `target_date` (Date, nullable), `status` (`'draft' \| 'published' \| 'archived'`, default `'draft'`), `created_by` (FK `users.id`), `created_at` |
| **`Subject`** | `subjects` | `id` (PK), `exam_id` (FK `exams.id`, nullable), `name` (str(120)), `description` (Text), `status` (`'draft' \| 'published' \| 'archived'`, default `'draft'`), `created_by` (FK `users.id`), `created_at` |
| **`Module`** | `modules` | `id` (PK), `subject_id` (FK `subjects.id`), `name` (str(120)), `description` (Text), `display_order` (Int, default `0`), `is_required` (Bool, default `True`), `pass_threshold` (Float, default `60.0`), `status` (`'draft' \| 'published' \| 'archived'`, default `'draft'`) |
| **`Question`** | `questions` | `id` (PK), `exam_id` (FK `exams.id`, nullable), `subject_id` (FK `subjects.id`, nullable), `module_id` (FK `modules.id`, nullable), `topic` (str(120), indexed), `subtopic` (str(120), nullable), `question_text` (Text), `options` (JSON dict `{"a":"...","b":"...","c":"...","d":"..."}`), `correct_answer` (str(10), option key e.g. `"b"`), `explanation` (Text, default `""`), `difficulty` (`'easy' \| 'medium' \| 'hard'`), `marks` (Float, default `1.0`), `review_link` (str(500), nullable), `source` (str(500), nullable — optional citation/YouTube URL), `content_hash` (str(64), indexed), `version` (Int, default `1`), `is_flagged` (Bool, default `False`), `flag_reason` (Text, nullable), `status` (`'draft' \| 'published' \| 'archived'`, default `'draft'`), `created_by` (FK `users.id`), `created_at` |
| **`Quiz`** | `quizzes` | `id` (PK), `title` (str(160)), `description` (Text), `exam_id` (nullable), `subject_id` (nullable), `module_id` (nullable), `quiz_type` (`'official' \| 'practice' \| 'adaptive'`), `is_competitive` (Bool, default `True`), `allow_confidence` (Bool, default `True`), `randomize_questions` (Bool, default `True`), `randomize_options` (Bool, default `True`), `time_limit_seconds` (Int, nullable), `max_attempts` (Int, nullable), `version` (Int, default `1`), `status` (`'draft' \| 'published' \| 'archived'`, default `'draft'`), `created_by` (FK `users.id`), `created_at` |
| **`QuizQuestion`** | `quiz_questions` | `id` (PK), `quiz_id` (FK `quizzes.id`), `question_id` (FK `questions.id`), `display_order` (Int, default `0`) — **Unique(`quiz_id`, `question_id`)** |
| **`AuditLog`** | `audit_logs` | `id` (PK), `actor_id` (FK `users.id`), `action` (str(60), e.g. `'quiz.publish'`, `'question.edit'`, `'question.flag'`, `'exam.archive'`, `'bank.export'`), `entity_type` (str(40)), `entity_id` (Int, nullable), `details` (JSON, nullable), `created_at` |

### 3.2 `app/models/learning.py` (M2 — 6 tables)

| Class | Table | Columns |
| :--- | :--- | :--- |
| **`QuizAttempt`** | `quiz_attempts` | `id` (PK), `user_id` (FK `users.id`), `quiz_id` (FK `quizzes.id`, nullable), `quiz_version` (Int, default `1`), `collection_id` (FK `custom_quiz_collections.id`, nullable), `live_session_id` (FK `live_sessions.id`, nullable), `source_type` (`'official_quiz' \| 'custom_collection' \| 'mistake_quiz' \| 'revision_quiz' \| 'exam_practice' \| 'live_session'`), `is_competitive` (Bool, default `True`), `status` (`'in_progress' \| 'submitted' \| 'expired'`), `started_at`, `expires_at` (nullable), `submitted_at` (nullable), `score` (Float, default `0`), `max_score` (Float, default `0`), `accuracy_pct` (Float, default `0`), `points_awarded` (Int, default `0`), `time_taken_seconds` (Int, default `0`) |
| **`AttemptItem`** | `attempt_items` | `id` (PK), `attempt_id` (FK `quiz_attempts.id`), `question_id` (FK `questions.id`, nullable, `ondelete='SET NULL'`), `display_order` (Int, default `0`), `question_version` (Int), `question_snapshot` (JSON: `{question_text, options, correct_answer, explanation, topic, subtopic, difficulty, marks, review_link, source, module_id, subject_id, exam_id}`), `selected_option` (str(10), nullable), `is_correct` (Bool, nullable), `marks_awarded` (Float, default `0`), `confidence` (`'low' \| 'medium' \| 'high'`, nullable), `response_time_seconds` (Float, nullable) — **Unique(`attempt_id`, `question_id`)** |
| **`MistakeEntry`** | `mistake_entries` | `id` (PK), `user_id` (FK `users.id`), `question_id` (FK `questions.id`), `last_selected_option` (str(10)), `wrong_count` (Int, default `1`), `consecutive_correct` (Int, default `0`), `status` (`'active' \| 'reviewed' \| 'resolved'`), `last_wrong_at`, `resolved_at` (nullable) — **Unique(`user_id`, `question_id`)** |
| **`RevisionSchedule`** | `revision_schedules` | `id` (PK), `user_id` (FK `users.id`), `question_id` (FK `questions.id`, nullable), `topic` (str(120), nullable), `subject_id` (FK `subjects.id`, nullable), `interval_days` (Int, default `1`), `ease_step` (Int, default `0`), `due_date` (Date), `last_reviewed_at` (nullable), `reason` (str(255)) |
| **`UserExamGoal`** | `user_exam_goals` | `id` (PK), `user_id` (FK `users.id`), `exam_id` (FK `exams.id`, nullable), `subject_id` (FK `subjects.id`, nullable), `title` (str(120)), `exam_date` (Date), `target_topics` (JSON list of str, nullable), `created_at` |
| **`StudyPlanTask`** | `study_plan_tasks` | `id` (PK), `user_id` (FK `users.id`), `goal_id` (FK `user_exam_goals.id`), `topic` (str(120)), `priority_score` (Float), `reason` (str(255)), `planned_date` (Date), `status` (`'pending' \| 'completed' \| 'overdue'`) |

### 3.3 `app/models/live.py` (M3 — 7 tables)

| Class | Table | Columns |
| :--- | :--- | :--- |
| **`CustomQuizCollection`** | `custom_quiz_collections` | `id` (PK), `user_id` (FK `users.id`), `subject_id` (FK `subjects.id`, nullable), `exam_id` (FK `exams.id`, nullable), `name` (str(120)), `module_ids` (JSON list of ints), `topic_filters` (JSON list of str, nullable), `difficulty_filter` (str(10), nullable), `question_count` (Int, default `10`), `created_at` |
| **`LiveSession`** | `live_sessions` | `id` (PK), `room_code` (str(8), unique — 6-char uppercase), `name` (str(120)), `host_id` (FK `users.id`), `quiz_id` (FK `quizzes.id`), `status` (`'lobby' \| 'active' \| 'paused' \| 'ended'`), `question_ids` (JSON list of ints), `current_index` (Int, default `-1`), `question_duration_sec` (Int, default `30`), `question_started_at` (DateTime, nullable), `question_closes_at` (DateTime, nullable), `created_at`, `ended_at` (nullable) |
| **`LiveParticipant`** | `live_participants` | `id` (PK), `session_id` (FK `live_sessions.id`), `user_id` (FK `users.id`), `status` (`'joined' \| 'answering' \| 'submitted' \| 'disconnected'`), `total_points` (Int, default `0`), `correct_count` (Int, default `0`), `total_response_ms` (Int, default `0`), `joined_at` — **Unique(`session_id`, `user_id`)** |
| **`LiveAnswer`** | `live_answers` | `id` (PK), `session_id` (FK `live_sessions.id`), `user_id` (FK `users.id`), `question_id` (FK `questions.id`), `question_index` (Int), `selected_option` (str(10)), `is_correct` (Bool), `response_ms` (Int), `points_awarded` (Int), `submitted_at` — **Unique(`session_id`, `user_id`, `question_index`)** |
| **`ModuleProgress`** | `module_progress` | `id` (PK), `user_id` (FK `users.id`), `subject_id` (FK `subjects.id`), `module_id` (FK `modules.id`), `best_score_pct` (Float, default `0`), `latest_score_pct` (Float, default `0`), `attempts_count` (Int, default `0`), `is_passed` (Bool, default `False`), `passed_at` (nullable) — **Unique(`user_id`, `module_id`)** |
| **`Achievement`** | `achievements` | `id` (PK), `code` (str(50), unique), `name` (str(80)), `description` (str(255)), `category` (str(30)), `icon` (str(50), default `'bi-trophy'`) |
| **`UserAchievement`** | `user_achievements` | `id` (PK), `user_id` (FK `users.id`), `achievement_id` (FK `achievements.id`), `unlocked_at` — **Unique(`user_id`, `achievement_id`)** |

**14 Seeded `Achievement.code` Values:**
`first_quiz`, `streak_2`, `streak_7`, `streak_14`, `streak_30`, `syllabus_50`, `syllabus_75`, `syllabus_90`, `syllabus_100`, `perfect_run`, `module_master`, `subject_champion`, `comeback`, `consistent_learner`.

*(Subject Completion is computed live from `ModuleProgress` + `Module` so it never goes out of sync!)*

---

## 4. Canonical JSON Question Bank Schema (`v1.0`)

```json
{
  "schema_version": "1.0",
  "metadata": {
    "title": "Flask Basics Quiz",
    "exam": null,
    "subject": "Full Stack Development",
    "module": "Flask"
  },
  "questions": [
    {
      "question_text": "Which HTTP status code indicates a resource was created?",
      "options": {
        "a": "200 OK",
        "b": "201 Created",
        "c": "204 No Content",
        "d": "400 Bad Request"
      },
      "correct_answer": "b",
      "explanation": "201 Created means the request succeeded and created a new resource.",
      "topic": "HTTP & REST",
      "subtopic": "Status Codes",
      "difficulty": "easy",
      "marks": 1,
      "review_link": "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/201",
      "source": "https://www.youtube.com/watch?v=example"
    }
  ]
}
```
- **Required fields:** `question_text`, `options` (dict with ≥2 unique non-empty values), `correct_answer` (lowercase key present in `options`).
- **Defaults:** `difficulty="medium"` (must be `'easy' | 'medium' | 'hard'`), `marks=1.0` (`> 0`), `topic="General"`.
- **Optional fields:** `source` (optional reference citation or YouTube/article URL entered by the admin), `review_link` (optional study link), `subtopic`, `explanation`.
- **Legacy input mapping (optional helper in M1):** Accept `Question` → `question_text`, `Answer` → `correct_answer`, `Options` → `options`, `Topic` → `topic`, `Subtopic` → `subtopic`, `Source` → `source`.
- **Duplicate detection hash:**
  ```python
  def make_content_hash(q_text: str, options: dict) -> str:
      norm = lambda s: " ".join(str(s).lower().split())
      raw = norm(q_text) + "|" + "|".join(sorted(norm(v) for v in options.values()))
      return hashlib.sha256(raw.encode("utf-8")).hexdigest()
  ```

---

## 5. Exact Formulas (Easy to Explain in Viva)

1. **Live Quiz Fair Scoring (M3):**
   - Wrong or submitted after `question_closes_at`: `0 pts`.
   - Correct: `100 + math.floor(20 * max(0.0, min(1.0, 1.0 - response_ms / (duration_sec * 1000))))` → **100–120 pts**.
   - Tie-break: `total_points` DESC → `correct_count` DESC → `total_response_ms` ASC.
2. **Official Quiz Points & Anti-Farming (M3):**
   - Non-competitive or `custom_collection` attempts: `0 pts`.
   - First submitted official attempt for a quiz: `round(accuracy_pct)` (0–100 pts).
   - Replay of the same quiz within 24h: `0 pts` (still updates personal best & mistakes).
   - Replay after 24h: only improvement bonus `max(0, round(new_accuracy_pct - prev_best_accuracy_pct))`.
   - Save on `QuizAttempt.points_awarded` and add to `User.total_points`.
3. **Module Pass & Subject Completion (M3):**
   - Module passed when official module quiz `accuracy_pct >= module.pass_threshold`.
   - Subject complete when **all** published `Module`s with `is_required == True` are passed.
   - Normalized subject score = `sum(best_score_pct of required modules) / count(required modules)`.
4. **Daily Streak (M3):**
   - Local date = `datetime.now(ZoneInfo("Asia/Kolkata")).date()`.
   - Qualifies when user completes ≥1 submitted quiz (≥5 answered items), live session (≥1 answer), or review session.
   - Same day = no change · Yesterday = `current_streak += 1` · Older/None = `1`. Update `longest_streak`.
5. **Revision Priority Score (M2, 0–100):**
   - `priority = 0.40*weakness + 0.25*urgency + 0.20*recency_gap + 0.15*importance`
   - `weakness = 100 - topic_accuracy` (default `70` if never attempted)
   - `urgency = clamp(100 * (1 - days_until_exam / 30), 10, 100)`
   - `recency_gap = clamp((days_since_last_review / 14) * 100, 0, 100)`
   - `importance = 100` if topic in `target_topics`, else `50`
6. **Readiness Score Estimate (M2, min 10 answered questions):**
   - `readiness = 0.45*recent_accuracy + 0.30*syllabus_coverage + 0.15*consistency + 0.10*resolved_ratio`
   - Must display: *"Estimated indicator based on available assessments — not a guarantee of exam results."*
7. **Spaced Repetition (M2):**
   - `INTERVALS = [1, 3, 7, 14]` days. Correct → `ease_step = min(ease_step + 1, 3)`. Wrong → `ease_step = 0` (`1` day).
8. **Question Difficulty Review (M1, min 10 attempts):**
   - `>80%` correct = `'easy'`, `40–80%` = `'medium'`, `<40%` = `'hard'`. Flag mismatch if assigned ≠ observed.

---

## 6. The ONE Shared Hook + Socket.IO Contract

### `app/services/hooks.py` (Called on EVERY attempt submit — M2 solo & M3 live end)
```python
def on_attempt_completed(attempt_id: int) -> dict:
    from app.services.scoring import update_mistake_notebook, update_revision_schedule
    from app.services.community import (
        update_module_progress,
        award_quiz_points,
        update_user_streak,
        evaluate_achievements,
    )

    # M2 updates
    update_mistake_notebook(attempt_id)
    update_revision_schedule(attempt_id)

    # M3 updates
    update_module_progress(attempt_id)
    points_awarded = award_quiz_points(attempt_id)
    update_user_streak(attempt_id)
    new_achievements = evaluate_achievements(attempt_id)

    return {"points_awarded": points_awarded, "new_achievements": new_achievements}
```
*(If a teammate's function isn't written yet during early testing, stub it with `return 0` / `return []` so everyone can test independently!)*

### Custom Collection → Quiz Runner Bridge (M3 → M2)
- `/collections/<id>/start` (**M3**) creates a `QuizAttempt` (`source_type='custom_collection'`, `collection_id=id`, `is_competitive=False`, `status='in_progress'`) + `AttemptItem` rows with `question_snapshot`, then redirects to **`/quiz/attempt/<attempt_id>`** (**M2**).

### Option Randomization Rule (No Extra Columns)
- Shuffle option keys deterministically on render: `random.Random(f"{attempt.id}-{item.id}").shuffle(keys)` so refreshing keeps the same order.

### Socket.IO Events (`app/community/events.py` — M3, room = `session.room_code`)

| Direction | Event | Payload |
| :--- | :--- | :--- |
| Client → Server | `join_room` / `leave_room` / `reconnect_sync` | `{"room_code": "AB12CD"}` |
| Client → Server | `host_start` / `host_next` / `host_pause` / `host_end` | `{"room_code": "AB12CD"}` *(host only)* |
| Client → Server | `submit_answer` | `{"room_code": "AB12CD", "question_index": 0, "selected_option": "b"}` |
| Server → Client | `lobby_update` | `{"status": "lobby", "participants": [...], "host_id": 1, "quiz_title": "..."}` |
| Server → Client | `question_started` | `{"index": 0, "total": 10, "question_text": "...", "options": {...}, "closes_at": "ISO", "duration_sec": 30}` *(NO `correct_answer`!)* |
| Server → Client | `participant_status` | `{"user_id": 2, "username": "...", "status": "submitted"}` *(NO `selected_option`!)* |
| Server → Client | `leaderboard_update` | `{"entries": [{"user_id": 2, "username": "...", "points": 115, "correct_count": 1}]}` |
| Server → Client | `question_closed` | `{"index": 0, "correct_answer": "b", "explanation": "...", "distribution": {"a": 1, "b": 4}}` |
| Server → Client | `session_paused` / `session_ended` / `error_event` | `{"paused": true}` / `{"summary_url": "/live/<room_code>/summary"}` / `{"message": "..."}` |

---

## 7. MEMBER 1 ORDERS — Content, Admin, Exam Bank & Analytics

**Folders you own:** `app/models/core.py` *(coordinate any Day 1 changes)*, `app/admin/`, `app/services/importer.py`, `app/templates/admin/`, `app/static/js/admin/`, **plus shared UI accessibility polish** (`app/templates/base.html`, `app/static/css/main.css`, `app/static/js/accessibility.js`).
**Sections covered:** **A, I, L-admin, N (admin + catalogue), O, K (`AuditLog`), and Global Reading Accessibility / Dark Mode**.

### Routes to Build
| URL | Method | Who | What It Does |
| :--- | :---: | :---: | :--- |
| `/admin` | GET | admin, uploader | Admin Quiz Dashboard: quiz counts, question counts, topic/difficulty distribution, publication status, attempt stats. |
| `/admin/subjects` (+ `/create`, `/<id>/edit`, `/<id>/delete`) | GET/POST | admin | Create/edit/archive/publish Subjects. |
| `/admin/subjects/<id>/modules` (+ create/edit/reorder/archive) | GET/POST | admin | Manage Modules (`display_order`, `is_required`, `pass_threshold`). |
| `/admin/exams` (+ create/edit/publish/archive) | GET/POST | admin | Manage Exams (JEE, GATE, NEET, etc. — no hardcoding!). |
| `/admin/quizzes` (+ create/edit/publish/archive) | GET/POST | admin, uploader | Create/edit quizzes (`quiz_type`, `time_limit_seconds`, `max_attempts`, `randomize_*`, `allow_confidence`). Editing questions increments `version` without altering old `AttemptItem` snapshots. |
| `/admin/questions/new` | GET/POST | admin, uploader | **User-friendly GUI Question Builder:** clean Bootstrap 5 form (no raw JSON needed!) with dropdowns for Exam / Subject / Module / optional existing Quiz (to append directly), `question_text`, Options A–D (radio button to pick the correct answer + optional "+ Add Option"), `topic`, `subtopic`, `difficulty`, `marks`, `explanation`, optional `source` (citation/YouTube URL) & `review_link`. Shows a **live student-view preview card**, **"Save & Add Another"** (keeps Exam/Subject/Module/Topic selected), and validates with the **exact same** `importer.py` validator & `content_hash` duplicate check. |
| `/admin/import` | GET/POST | admin, uploader | Paste Python dict OR upload `.json` file → parse & validate → store preview in session/temp memory → show **Preview Table** with errors & duplicate warnings (`content_hash`). *(Includes tab linking to `/admin/questions/new` GUI builder.)* |
| `/admin/import/confirm` | POST | admin, uploader | Insert validated questions into PostgreSQL (`questions`, optional `Quiz` + `QuizQuestion`), log to `AuditLog`. |
| `/admin/questions/<id>/flag` | POST | admin | Flag/unflag confusing or wrong question with `flag_reason`; log to `AuditLog`. |
| `/admin/questions/<id>/export/<fmt>` or `/admin/quizzes/<id>/export/<fmt>` | GET | **uploader (own) or admin** | Download standardized **`json`** or **`txt`** generated **in memory** (`io.StringIO` + `send_file`). Log `'bank.export'` in `AuditLog`. |
| `/admin/analytics` | GET | admin, uploader | Question Quality Analytics: accuracy %, avg response time, distractor Chart.js bar chart, assigned vs observed difficulty (show sample-size warning when `<10` attempts). |
| `/admin/audit-logs` | GET | admin | Table of recent admin actions (publish, edit, flag, archive, export). |
| `/exams` & `/exams/<id>` | GET | logged-in | Public **Exam Catalogue**: browse published exams, syllabus, subjects/modules/topics, and button linking to M2's `/quiz/practice?exam_id=<id>`. |

### Global Student Reading, Accessibility & Final GUI Polish (Assigned to M1 — Works on Every Page)
Because students spend hours reading questions and explanations, add a compact **Accessibility / Display menu** in the `base.html` navbar (saved in `localStorage` — zero extra DB tables!):
- **Dark Mode** toggle (use Bootstrap 5.3's native `data-bs-theme="dark"` / `"light"`).
- **High-Contrast Reading Mode** toggle (stronger text/border contrast, crisp focus outlines, no low-contrast gray text).
- **Font Size** toggle (`Normal` / `Large` / `Extra Large`, applied via CSS root class on `<html>`).
- **Reading Comfort:** generous line height (`1.6`), readable max-width on question cards, `aria-label` attributes on icon buttons, keyboard-friendly focus rings (`:focus-visible`), and **do not** use hardcoded `bg-white` / dark-only colors that break dark mode (use Bootstrap adaptive classes like `bg-body`, `bg-body-tertiary`, `text-body`).
- **Final Post-Merge GUI Polish Pass:** After M1 and M2 merge into `main`, standardize card spacing, button styles, mobile responsiveness, Dark Mode consistency across all pages (including replacing any leftover `bg-white` classes), and delete `app/templates/placeholder.html` once unused.

### Definition of Done for M1
- Importing a bad JSON shows clear error messages (never crashes with 500).
- Duplicate question triggers a warning before insert (both in JSON/dict import AND in the GUI `/admin/questions/new` form).
- Optional `source` (including YouTube URLs) and `review_link` are preserved and exported back identically.
- GUI Question Builder lets an admin/uploader add or append a question to any module or quiz without writing JSON, reusing `importer.py` validation.
- Exporting a question bank as JSON and re-importing it works seamlessly.
- Unauthorized student gets `403` on `/admin/*` and export routes.
- Another uploader cannot export someone else's unpublished bank (only owner or `admin`).

### M1 7-Day Plan
- **Day 1:** Shared repo skeleton + `core.py` + `seed.py` (with team).
- **Day 2:** Subjects, Modules, Exams CRUD + `AuditLog` writes.
- **Day 3:** `app/services/importer.py` (validate dict/JSON, `content_hash`, optional legacy key adapter).
- **Day 4:** `/admin/import` upload + preview-before-publish UI + `/admin/import/confirm`.
- **Day 5:** Quiz CRUD + versioning + GUI Question Builder (`/admin/questions/new` with live preview & "Save & Add Another") + `/exams` catalogue browse UI.
- **Day 6:** In-memory JSON/TXT export (uploader/admin check) + Question Quality Analytics + Chart.js + flagging.
- **Day 7:** Admin Quiz Dashboard stats, `/admin/audit-logs`, test bad files + permissions.

### M1 Copy-Paste AI Prompt
> I am **Member 1**. Follow `RULEBOOK.md` strictly—use exact table/class/column/route names, \$0 Render+Neon rules, no Alembic/WTForms/slugs, and do not ask clarification questions. Build only inside `app/admin/`, `app/services/importer.py`, `app/models/core.py`, `app/templates/admin/`, `app/static/js/admin/`, plus global reading/accessibility controls in `app/templates/base.html`, `app/static/css/main.css`, and `app/static/js/accessibility.js`. Implement **PART A** only: Sections **A (including `/admin/questions/new` GUI Question Builder with live preview & "Save & Add Another" reusing `importer.py`), I, L-admin, N (admin + `/exams` browse), O (in-memory JSON/TXT export for owner uploader or admin), K (`AuditLog`), and a `localStorage`-saved Accessibility menu (Dark Mode via `data-bs-theme`, High-Contrast Reading Mode, Font Size Normal/Large/XL, keyboard focus rings, ARIA labels)**. Write clean Bootstrap 5 HTML templates extending `base.html` and Chart.js charts for analytics. Do **NOT** build anything in **PART B — Future Scope**.

---

## 8. MEMBER 2 ORDERS — Quiz Engine, Mistake Notebook, Revision & Deadline Guard

**Folders you own:** `app/models/learning.py`, `app/learning/`, `app/services/scoring.py`, `app/templates/learning/`, `app/static/js/learning/`.
**Sections covered:** **B, E, G, H, K (solo integrity), N (exam practice + readiness)**. *(**F** and **J** are in **PART B — Future Scope**; do NOT build them now!)*

### Routes to Build
| URL | Method | What It Does |
| :--- | :---: | :--- |
| `/quiz` | GET | Browse published official quizzes & practice quizzes (filter by exam, subject, module, difficulty). Shows attempt count vs `max_attempts`. |
| `/quiz/start/<quiz_id>` | POST | Enforce `max_attempts`, create `QuizAttempt` (`status='in_progress'`, set `expires_at` if timed) + `AttemptItem` rows with full `question_snapshot`, redirect to `/quiz/attempt/<id>`. |
| `/quiz/practice` | GET/POST | Create targeted practice attempt from query params (`exam_id`, `subject_id`, `module_id`, `topic`, `difficulty`, `count`), `is_competitive=False`, `source_type='exam_practice'`. |
| `/quiz/attempt/<attempt_id>` | GET | Render quiz UI (owner only!). Timer countdown, deterministic shuffled options, optional confidence picker (`High`/`Medium`/`Low`) when allowed. **Never include `correct_answer` or `explanation` in HTML/JS.** |
| `/quiz/attempt/<attempt_id>/submit` | POST | Double-submit guard (`if status != 'in_progress': redirect`), expire check (`now > expires_at`), grade server-side, save `AttemptItem` fields + totals, set `status='submitted'`, call **`on_attempt_completed(attempt.id)`**, redirect to results. |
| `/quiz/attempt/<attempt_id>/results` | GET | Show score, accuracy, time taken, topic breakdown (Chart.js), explanations, clickable `review_link` & `source` (YouTube link if present), confidence feedback, and newly unlocked achievements toast. |
| `/revision` | GET | **Mistake Notebook** (filter by topic/status, repeat-error count `wrong_count`, stored explanation & links) + **Daily Spaced Repetition Queue** (due today, transparent `reason`, "Review Early" manual override button). |
| `/revision/mistake-quiz` | POST | Generate a `mistake_quiz` attempt from the user's `active` `MistakeEntry` items (`is_competitive=False`). |
| `/revision/mistakes/<id>/mark` | POST | Mark a mistake as `reviewed` or `resolved`. |
| `/revision/confidence` | GET | **Confidence Calibration Dashboard:** 4 categories (Correct+High, Correct+Low, Incorrect+Low, **Incorrect+High = Misconception**), topic Chart.js chart, disclaimer explaining confidence is self-reported. |
| `/deadline` | GET | **Deadline Guard Dashboard:** exam countdown cards, pacing/overdue alerts, **Readiness Score estimate** (min 10 answered + honest disclaimer), explainable prioritized Study Roadmap (`StudyPlanTask`). |
| `/deadline/goals` (+ create/delete) | POST | Add/remove `UserExamGoal` (exam/subject, date, optional `target_topics`). Auto-generates/refreshes `StudyPlanTask` rows. |
| `/deadline/tasks/<id>/toggle` | POST | Mark a study plan task `completed` / `pending` and update pacing alerts. |

### Shared Functions M2 Must Export in `app/services/scoring.py`
- `update_mistake_notebook(attempt_id: int)` — inserts/increments `MistakeEntry` on wrong answers; increments `consecutive_correct` on right answers (auto-marks `resolved` at `2` consecutive correct).
- `update_revision_schedule(attempt_id: int)` — schedules `[1, 3, 7, 14]` days (resets to `1` on fail) with transparent `reason`.

### Definition of Done for M2
- Inspecting page source during a quiz reveals **zero** correct answers or explanations.
- Double-clicking Submit or refreshing submit does **not** double-score.
- Editing a question in M1's admin panel does **not** change an old completed attempt's results (`question_snapshot`).
- Completing any quiz calls `on_attempt_completed(attempt.id)` cleanly.
- Readiness score clearly shows the estimate disclaimer (and `"Not enough data yet"` below 10 answers).

### M2 7-Day Plan
- **Day 1:** Shared repo skeleton + `learning.py` (with team).
- **Day 2:** Quiz browse, start (`question_snapshot`), interactive runner UI + server-side timer & grading + results page.
- **Day 3:** `scoring.py` mistake capture & spaced-repetition functions + wire `on_attempt_completed()`.
- **Day 4:** Mistake Notebook UI, mistake-only quiz generator, resolution status, Daily Review Queue + manual override.
- **Day 5:** Confidence Calibration (H/M/L capture, 4-quadrant logic, Chart.js misconception dashboard).
- **Day 6:** Deadline Guard (goals CRUD, priority formula, explainable roadmap tasks, pacing alerts, Readiness estimate).
- **Day 7:** Exam practice filters, edge-case checks (expired timer, double submit, `max_attempts`), polish UI & verify `on_attempt_completed()` end-to-end.

### M2 Copy-Paste AI Prompt
> I am **Member 2**. Follow `RULEBOOK.md` strictly—use exact table/class/column/route names, \$0 Render+Neon rules, no Alembic/WTForms/slugs, and do not ask clarification questions. Build only inside `app/learning/`, `app/services/scoring.py`, `app/models/learning.py`, `app/templates/learning/`, and `app/static/js/learning/`. Implement **PART A** only: Sections **B, E, G, H, K (solo integrity: server scoring, timer/expiry, `max_attempts`, snapshots, double-submit guard), and N (exam practice + readiness)**, and call `on_attempt_completed(attempt.id)` on submit. Export `update_mistake_notebook(attempt_id)` and `update_revision_schedule(attempt_id)` in `app/services/scoring.py`. Do **NOT** build anything in **PART B — Future Scope** (no **F** adaptive mode, no **J** AI/LLM code).

---

## 9. MEMBER 3 ORDERS — Friends, Import Sets, Custom Sets, Leaderboards & Achievements *(YOU)*

**Folders you own:** `app/models/live.py`, `app/community/`, `app/services/community.py`, `app/templates/community/`, `app/static/js/community/`.
**Sections covered:** **Friends System (+ Import Module/Subject/Collection), D, L-student, M**. *(Live Group Quiz Rooms moved to **PART B — Future Scope**.)*

### Routes Built
| URL | Method | What It Does |
| :--- | :---: | :--- |
| `/friends` | GET | Search students, view incoming/outgoing friend requests, and accepted friends list (points, streak, modules passed). |
| `/friends/request/<user_id>` | POST | Send a friend request (prevents self/duplicates). |
| `/friends/respond/<friendship_id>` | POST | Accept or decline an incoming friend request. |
| `/friends/remove/<friendship_id>` | POST | Remove a friend. |
| `/friends/<friend_id>` | GET | **Accepted friends only:** view friend's modules completed, subjects completed, recent quiz marks, earned badges, Chart.js **side-by-side comparison**, and **"Import"** buttons for every Subject, Module, and Custom Set. |
| `/friends/<friend_id>/import` | POST | Clone a friend's `subject`, `module`, or `collection` into your own `CustomQuizCollection` (never duplicates official Subject/Module rows!). |
| `/collections` | GET | List user's saved `CustomQuizCollection`s, **grouped by Subject** with **clear type differentiation**: filter tabs/sidebar (`All` · `Full Subjects` · `Single Modules` · `Custom Mixes`), a **Subject dropdown filter**, and a visible **Set Type badge** (`Full Subject` / `Module` / `Custom Mix` + `"from <friend>"` when imported). |
| `/collections/create`, `/<id>/edit`, `/<id>/delete` | GET/POST | Subject filter dropdown + **modules grouped into per-Subject cards** (with per-subject *Select all / Clear* buttons, per-module published question count, and live selected count summary), topic/difficulty filters, and question count. |
| `/collections/<id>/start` | POST | Creates `QuizAttempt` (`source_type='custom_collection'`, `is_competitive=False`) + `AttemptItem` snapshots, redirects to M2's `/quiz/attempt/<attempt_id>`. |
| `/leaderboards` | GET | Tabs for **Global Hall of Fame** (`User.total_points`), **Module Leaderboards**, and **Subject Completion Leaderboard** (ONLY users who passed ALL published required modules). |
| `/achievements` & `/achievements/recent.json` | GET | Achievement Dashboard (earned/locked, streak/mastery progress, personal bests) + JSON endpoint for toast notifications. |

### Shared Functions Exported in `app/services/community.py`
- `update_module_progress(attempt_id: int)`
- `award_quiz_points(attempt_id: int) -> int` *(enforces anti-farming rules)*
- `update_user_streak(attempt_id: int)` *(Asia/Kolkata daily streak on `User`)*
- `evaluate_achievements(attempt_id: int) -> list[dict]` *(all 14 achievement codes)*

### M3 Copy-Paste AI Prompt
> I am **Member 3**. Follow `RULEBOOK.md` strictly—use exact table/class/column/route names, \$0 Render+Neon rules, no Socket.IO/Alembic/WTForms/slugs, and do not ask clarification questions. Build only inside `app/community/`, `app/services/community.py`, `app/models/live.py`, `app/templates/community/`, and `app/static/js/community/`. Implement **PART A** only: **Friends List (requests, accepted-only progress profile with modules/subjects/marks & Chart.js comparison, import module/subject/collection into own `CustomQuizCollection`), Custom Collections, Leaderboards (Global, Module, Subject Completion), Streaks, and 14 Achievements**. Do **NOT** build anything in **PART B — Future Scope** (no Live Rooms).

---

## 10. End-to-End Demo Script (Matches Blueprint) & Handoff Checklist

### 10-Step Demo Walkthrough
1. **(M1)** Admin logs in, creates/opens **Full Stack Development** with modules HTML, CSS, JavaScript, Flask.
2. **(M1)** Admin imports a JSON question bank (or adds one via the GUI Question Builder with an optional YouTube `source` link), previews errors/duplicates, publishes it.
3. **(M3)** Student builds a custom collection (**HTML + JavaScript**) and launches it (redirects into **M2**'s runner).
4. **(M2)** Student submits with confidence ratings → gets results, topic analysis, explanations, clickable YouTube/review link.
5. **(M2)** Student opens **Mistake Notebook** + **Confidence Calibration** (sees misconception alert) → takes Mistake-Only quiz and improves.
6. **(M3)** Student unlocks an achievement (e.g., `first_quiz` or `streak_2`) → views **Achievements Dashboard**.
7. **(M3)** Log in as `student1` and `student2` → send & accept friend request → view friend's modules, subjects, marks & **Chart.js comparison** → **import a module/subject from friend** into your own Custom Sets!
8. **(M1 + M2)** Admin opens **Exam Catalogue** (`GATE CS`) / uploads exam bank → student opens **Deadline Guard**, adds exam date, sees countdown, priority roadmap, and Readiness estimate.
9. **(M3)** View **Module Leaderboard** and **Subject Completion Leaderboard** (only users who passed all required modules).
10. **(M1)** Admin checks **Question Quality Analytics**, flags a confusing question, exports bank as **JSON** & **TXT** (verifying historical attempt results didn't change).

### Handoff Checklist (Before Any Teammate Goes Offline for a Month)
- [ ] Pin exact versions in `requirements.txt` and write `3.11.9` in `.python-version`.
- [ ] Confirm `seed.py` runs cleanly on an empty database without crashing.
- [ ] At least one teammate attending the demo has access to **GitHub**, **Neon**, and **Render**.
- [ ] Remember: **No 24/7 pinger.** Open the Render URL once **2 minutes before presenting** to wake the app up.

---

# PART B — FUTURE SCOPE (NOT IN THIS DEMO — DO NOT BUILD NOW)

> **Important for Humans & AI Assistants:** Everything in this part is **intentionally excluded** from the current demo to keep the build clean, free, and achievable for a 2nd-year team. Do **not** install packages, create tables, add API keys, or write code for any item below unless the team explicitly starts a post-demo v2 sprint.

### 1. Section C — Real-Time Live Group Quiz Rooms (+ Optional Room Chat)
- **Why deferred:** Replaced in the current demo with the **Friends List + Progress Comparison + Import Module/Subject/Collection** feature, which runs reliably on standard HTTP without WebSocket/`gevent` complexity.
- **What it would add later:** `LiveSession`, `LiveParticipant`, `LiveAnswer` tables, Flask-SocketIO (`gevent`) rooms with 6-character codes, synchronized host-controlled questions & timers, optional live room text chat, instant leaderboard updates, reconnect sync, and post-session Group Heatmaps.

### 2. Section J — AI-Assisted Learning (Optional Supplementary Module)
- **What it would add:** "Explain My Answer" button after an incorrect answer, simplified concept explanation, answer comparison (why chosen option is wrong vs. correct), concise topic summary, and related practice question suggestions.
- **Planned safeguards when built later:**
  - Ground every prompt in the stored `question_text`, `options`, `correct_answer`, `explanation`, and `topic`.
  - Clearly label outputs as supplementary AI content (not guaranteed accurate).
  - Never send unnecessary personal student data; keep API keys in env vars (`GEMINI_API_KEY` or `GROQ_API_KEY`).
  - Cache responses in a future `AICache(id, question_id, question_version, selected_option, content_json)` table to stay within free-tier rate limits.
  - Always fall back to the stored PostgreSQL `explanation` + `review_link` / `source` if the API fails or rate-limits.

### 3. Section F — Adaptive Quiz System (Rule-Based)
- **What it would add:** Dynamic difficulty switching and topic-aware question selection inside a live attempt (`quiz_type='adaptive'`), while keeping fixed `official` quizzes untouched for fair comparisons.
- **Planned rule when built later:** Rolling window of the last 3 answered questions — `3/3` correct steps up difficulty (`easy → medium → hard`), `0–1/3` steps down, `2/3` stays — with a short explanation shown to the student (e.g., *"Moving to Hard after 3 straight correct answers"*).

### 4. Additional Post-Demo Enhancements
- **Downloadable Subject Completion Certificates (PDF):** Generate a certificate automatically once a user completes all required modules in a subject.
- **Fuzzy Duplicate Question Detection:** Upgrade exact `content_hash` matching to similarity matching (e.g., `difflib` or trigram search) to catch slightly reworded duplicates.
- **Local File-Handling CLI (`scripts/file_bank_cli.py`):** Standalone local script demonstrating Python `open()` write/append and JSON Lines (JSONL) archival for offline backups.
- **Automated Test Suite (`pytest`):** Unit tests covering JSON validation, scoring caps, anti-farming rules, spaced-repetition intervals, and subject-completion eligibility.
- **Multi-Worker Socket.IO Scaling:** Add a Redis message queue + sticky sessions if user traffic ever outgrows a single Render worker.
- **Email Notifications & Password Reset:** Send deadline alerts, overdue revision reminders, and password-reset links via a free SMTP provider.
- **Alembic Migrations (`Flask-Migrate`):** Switch from `db.create_all()` to versioned schema migrations once the app has real long-term users whose data cannot be reseeded.
- **PWA / Mobile Offline Mode:** Installable mobile shell and offline review queue for studying without connectivity.

---

# PART C — TEAM GLOSSARY, OWNERSHIP & CONTRIBUTION MATRIX (For Viva & Reference)

## C.1 Plain-English Keyword & Tool Glossary

### Tools & Terms We ARE Using
| Keyword / Tool | Plain-English Meaning | How It's Used in Our Project |
| :--- | :--- | :--- |
| **Python 3.11** | Backend programming language | Runs all Flask logic, scoring, validation, and DB code (pinned in `.python-version` for Render). |
| **Flask** | Lightweight Python web framework | Handles URLs/routes, runs Python functions, returns HTML or JSON. |
| **Blueprint** | Group of related Flask routes in its own folder | Splits app into `auth`, `admin` (M1), `learning` (M2), and `community` (M3) so teammates don't overwrite each other's files. |
| **Jinja2** | Flask's built-in HTML template engine | Lets us write `{{ username }}`, loops/ifs, and reuse `base.html` across all pages. |
| **Flask-SQLAlchemy (ORM)** | Tool linking Python classes to DB tables | Lets us query PostgreSQL using Python objects instead of writing raw SQL everywhere. |
| **`db.create_all()`** | One-line SQLAlchemy table creator | Reads our Python model classes and creates any missing PostgreSQL tables automatically. |
| **PostgreSQL** | Relational database storing all app data | Stores users, exams, subjects, modules, questions, attempts, mistakes, friends, and badges. |
| **Neon** | Free cloud PostgreSQL hosting | Keeps our database alive permanently at \$0 (never expires, sleeps when idle). |
| **Pooled `DATABASE_URL`** | Neon URL containing `-pooler` | Shares connections cleanly under load; always preferred over the unpooled URL for Flask. |
| **`psycopg2-binary`** | Python driver/adapter for PostgreSQL | Translates Python SQLAlchemy queries into PostgreSQL wire commands (`postgresql+psycopg2://`). |
| **`pool_pre_ping=True`** | SQLAlchemy reconnect safety setting | Checks if Neon fell asleep before running a query and wakes/reconnects automatically. |
| **Flask-Login (`current_user`)** | Cookie-based user session manager | Tracks logged-in user across all 4 Blueprints without re-writing login code. |
| **Flask-WTF / CSRF (`csrf_token`)** | Cross-Site Request Forgery protection | Hidden token in every HTML `<form>` preventing fake external sites from submitting requests as the user. |
| **`werkzeug.security`** | Password hashing utility | Stores salted password hashes (`password_hash`)—never plain-text passwords. |
| **Render** | Free cloud web host | Pulls code from GitHub and runs our Flask app on a public HTTPS URL (ephemeral disk, wakes when visited). |
| **Gunicorn** | Production Python web server | Runs `gunicorn "run:app"` on Render (Flask's built-in server is only for local dev). |
| **Bootstrap 5 & Icons** | CDN CSS/UI component library | Navbars, cards, tables, badges, modals, responsive grids, and icons with zero build step. |
| **Chart.js** | JavaScript charting library (via CDN) | Renders Analytics, Confidence, Readiness, and You-vs-Friend comparison bar charts. |
| **`localStorage`** | Browser-side key/value memory | Saves Dark Mode, High Contrast, and Font Size preferences per user with zero DB tables. |
| **`data-bs-theme`** | Bootstrap 5.3 theme attribute | Switches the whole UI smoothly between Light and Dark themes. |
| **`seed.py`** | One-time idempotent demo data script | Fills DB with 4 demo accounts, `GATE CS`, `Full Stack Development`, 4 modules, 40 MCQs, 14 badges, and sample practice sets. |
| **`on_attempt_completed()`** | Single shared hook (`app/services/hooks.py`) | Triggered whenever a quiz finishes to run M2's mistake/revision updates and M3's progress/points/streak/badges. |
| **`question_snapshot`** | Copy of a question saved on `AttemptItem` | Ensures editing a question later in Admin never alters old completed quiz scores or explanations. |
| **`content_hash` (SHA-256)** | Fixed fingerprint of normalized question + options | Lets M1 catch duplicate questions reliably during import or GUI creation. |
| **`UTC` vs `Asia/Kolkata` (`ZoneInfo` / `tzdata`)** | Global clock vs. IST (+5:30) local calendar date | Timestamps stored in UTC; streaks use IST so the day flips at midnight IST instead of 5:30 AM. |
| **`io.StringIO` / `send_file()`** | In-memory file streaming | Builds downloadable JSON/TXT exports in RAM because Render's disk resets on restart. |
| **`.env` / `.env.example` / `.gitignore`** | Secret config / public blank template / Git ignore list | Keeps `SECRET_KEY` and `DATABASE_URL` off GitHub while showing teammates what to fill in. |
| **`requirements.txt` & `.python-version`** | Package list & Python version pin | Ensures teammates and Render install the exact same libraries and Python `3.11.9`. |
| **Git Branches & PRs** | Isolated workspaces (`member1`, `member2`, `member3`) | Prevents merge conflicts while building in parallel before merging into `main`. |

### Terms Intentionally Excluded from Current Demo (So Nobody Gets Confused)
- **Alembic (`Flask-Migrate`):** Step-by-step DB migration tool; replaced with `db.create_all()` + `seed.py` for simplicity.
- **WTForms classes:** Python-class form builders; replaced with plain HTML `<form>` tags + `CSRFProtect`.
- **UUID / Idempotency Key:** Long random anti-double-submit tokens; replaced with `if attempt.status != "in_progress": return redirect(...)`.
- **Slug columns:** Pretty URL text names (`/exams/gate-cs`); replaced with simple integer IDs (`/exams/1`).
- **Flask-SocketIO / `gevent` / Redis / Celery:** Real-time WebSocket & queue infrastructure; deferred with Live Rooms (Section C) to Part B.
- **GenAI / LLMs (`GEMINI_API_KEY` / `GROQ_API_KEY`):** AI explanation APIs; excluded for this demo (Section J, Part B).

---

## C.2 Member Control, Code Contributions & Section Ownership Matrix

> Every section **A–O** (plus shared setup, Friends/Import, and Accessibility) is explicitly mapped below so there are **zero unowned features** and clear talking points for every member's viva.

| Owner | Blueprint & Files Controlled | Database Tables Owned | Sections & Features Built |
| :--- | :--- | :--- | :--- |
| **Shared Foundation** *(Built & uploaded to `main` first)* | `run.py`, `seed.py`, `requirements.txt`, `.python-version`, `.gitignore`, `.env.example`, `app/__init__.py`, `app/config.py`, `app/models/__init__.py`, `app/auth/*`, `app/services/hooks.py`, `docs/RULEBOOK.md` | Shared wiring + `User` base auth fields | **Section K (Core Auth):** signup, login, logout, password hashing, RBAC (`@role_required`), CSRF protection, DB connection & `on_attempt_completed()` hook, demo seed script. |
| **Member 1** *(Content, Admin, Analytics & Global UI)* | `app/models/core.py`, `app/admin/*`, `app/services/importer.py`, `app/templates/admin/*`, `app/static/js/admin/*`, plus global UI polish (`app/templates/base.html`, `app/static/css/main.css`, `app/static/js/accessibility.js`) | `Exam`, `Subject`, `Module`, `Question`, `Quiz`, `QuizQuestion`, `AuditLog` *(+ `User` schema definition)* | **A** (Dict/JSON injector, preview, dup check, versioning, Admin Quiz Dashboard, **GUI Question Builder `/admin/questions/new`**) · **I** (Question Quality Analytics, distractors, difficulty check, flagging) · **K (`AuditLog`)** · **L-admin** (Subjects/Modules CRUD, required pass thresholds) · **N-admin & Catalogue** (Exams CRUD + `/exams` browse) · **O** (In-memory JSON/TXT export for owner uploader/admin) · **Global Reading & Accessibility** (Dark Mode, High Contrast, Font Size, line height, ARIA labels, keyboard focus rings). |
| **Member 2** *(Quiz Engine, Learning Loop & Deadline Guard)* | `app/models/learning.py`, `app/learning/*`, `app/services/scoring.py`, `app/templates/learning/*`, `app/static/js/learning/*` | `QuizAttempt`, `AttemptItem`, `MistakeEntry`, `RevisionSchedule`, `UserExamGoal`, `StudyPlanTask` | **B** (Deadline Guard: goals, countdown, priority score, study roadmap, alerts, Readiness estimate) · **E** (Mistake Notebook, repeat-error counter, mistake-only quizzes, resolution) · **G** (Confidence ratings H/M/L, 4-quadrant calibration, misconception detection) · **H** (Spaced Repetition 1/3/7/14d, reset on fail, Daily Review Queue, manual override) · **K (Solo Integrity)** (server-side grading, timer/expiry, `max_attempts`, `question_snapshot`, double-submit guard) · **N-practice** (exam-specific practice runner). |
| **Member 3 *(You)*** *(Friends, Custom Sets, Leaderboards & Achievements)* | `app/models/live.py`, `app/community/*`, `app/services/community.py`, `app/templates/community/*`, `app/static/js/community/*` | `CustomQuizCollection`, `Friendship`, `ModuleProgress`, `Achievement`, `UserAchievement` *(+ streak/points columns on `User`)* | **Friends System & Import Sets** (search, send/accept/decline/remove, accepted-only marks/modules/subjects profile, Chart.js You-vs-Friend comparison, **import module/subject/custom set from friend**) · **D** (anti-farming points, Global Hall of Fame, daily streaks, badges) · **L-student** (Custom Quiz Sets grouped by Subject with type differentiation, Module Leaderboards, Subject Completion Leaderboard using normalized avg score) · **M** (14 Achievements Dashboard, progress bars, personal bests, toast helper). |
| **Deferred (Part B — Future Scope)** *(No current owner — do NOT build now)* | *None in current demo* | *Future tables only* | **C** (Live Group Quiz Rooms + Socket.IO + optional room chat) · **F** (Adaptive Quiz System — rolling 3-question window) · **J** (Optional GenAI / LLM Explanations & cache). |

### Full Section Coverage Check (A → O)
- **A:** Member 1 ✅ · **B:** Member 2 ✅ · **C:** Part B (Future Scope) ⏭️ · **D:** Member 3 ✅ · **E:** Member 2 ✅
- **F:** Part B (Future Scope) ⏭️ · **G:** Member 2 ✅ · **H:** Member 2 ✅ · **I:** Member 1 ✅ · **J:** Part B (Future Scope) ⏭️
- **K:** Shared (Auth/RBAC/CSRF) + M1 (`AuditLog`) + M2 (Solo Integrity) ✅ · **L:** M1 (Admin CRUD) + M3 (Custom Sets & Leaderboards) ✅
- **M:** Member 3 ✅ · **N:** M1 (Admin + `/exams`) + M2 (Practice + Readiness) ✅ · **O:** Member 1 ✅
- **Bonus Demo Features:** Friends + Import Module/Subject/Collection → **Member 3** ✅ · GUI Question Builder → **Member 1** ✅ · Dark Mode / High Contrast / Accessibility & Final Post-Merge GUI Polish → **Member 1** ✅
