"""
Idempotent database seed script for Phase 1.
Safe to run multiple times — checks existing records before inserting.
Creates:
  - 4 demo users (admin, uploader, student1, student2)
  - 1 exam (GATE CS)
  - 1 subject (Full Stack Development) with 4 required modules (HTML, CSS, JavaScript, Flask)
  - 40 MCQs (10 per module)
  - 4 published official module quizzes
  - 14 standard achievements
"""
from datetime import date, timedelta

from app import create_app, db
from app.models import (
    Achievement,
    CustomQuizCollection,
    Exam,
    Module,
    ModuleProgress,
    Question,
    Quiz,
    QuizAttempt,
    QuizQuestion,
    Subject,
    User,
    utcnow,
)
from app.services.community import evaluate_achievements, update_module_progress
from app.services.importer import make_content_hash


DEMO_USERS = [
    ("admin", "admin@demo.com", "Admin@123", "admin"),
    ("uploader", "uploader@demo.com", "Upload@123", "uploader"),
    ("student1", "student1@demo.com", "Student@123", "student"),
    ("student2", "student2@demo.com", "Student@123", "student"),
]

ACHIEVEMENTS = [
    ("first_quiz", "First Quiz", "Complete your very first quiz attempt.", "performance", "bi-flag-fill"),
    ("streak_2", "Two-Day Streak", "Study on 2 consecutive days.", "streak", "bi-fire"),
    ("streak_7", "Week Warrior", "Maintain a 7-day study streak.", "streak", "bi-calendar-check"),
    ("streak_14", "Two-Week Focus", "Maintain a 14-day study streak.", "streak", "bi-lightning-charge-fill"),
    ("streak_30", "Monthly Scholar", "Maintain a 30-day study streak.", "streak", "bi-stars"),
    ("syllabus_50", "Halfway There", "Reach 50% mastery across required modules.", "mastery", "bi-pie-chart-fill"),
    ("syllabus_75", "Strong Grip", "Reach 75% mastery across required modules.", "mastery", "bi-graph-up-arrow"),
    ("syllabus_90", "Syllabus Scholar", "Reach 90% mastery across required modules.", "mastery", "bi-award-fill"),
    ("syllabus_100", "Complete Mastery", "Reach 100% average mastery across required modules.", "mastery", "bi-trophy-fill"),
    ("perfect_run", "Perfect Run", "Score 100% on an official quiz.", "performance", "bi-bullseye"),
    ("module_master", "Module Master", "Pass your first required module.", "completion", "bi-patch-check-fill"),
    ("subject_champion", "Subject Champion", "Pass all required modules in a subject.", "completion", "bi-gem"),
    ("comeback", "Comeback", "Improve a previous quiz score by 20% or more.", "improvement", "bi-arrow-up-circle-fill"),
    ("consistent_learner", "Consistent Learner", "Complete 5 qualifying quizzes or reviews.", "consistency", "bi-journal-check"),
]

SAMPLE_QUESTIONS = {
    "HTML": [
        ("Which HTML5 element is used for the main navigation links of a site?",
         {"a": "<nav>", "b": "<menu>", "c": "<section>", "d": "<aside>"}, "a",
         "Semantic <nav> clearly marks major navigation blocks for browsers and screen readers.",
         "Semantic HTML", "Elements", "easy", "https://developer.mozilla.org/en-US/docs/Web/HTML/Element/nav"),
        ("Which attribute specifies alternative text when an image cannot load?",
         {"a": "title", "b": "alt", "c": "caption", "d": "aria-src"}, "b",
         "The alt attribute improves accessibility and displays fallback text if loading fails.",
         "Media", "Images", "easy", "https://developer.mozilla.org/en-US/docs/Web/HTML/Element/img"),
        ("Which input type provides basic built-in email format validation?",
         {"a": "text", "b": "email", "c": "mail", "d": "address"}, "b",
         "type='email' triggers email format checks and mobile email keyboards.",
         "Forms", "Inputs", "easy", None),
        ("What does the <label for='id'> element associate with?",
         {"a": "A form action URL", "b": "The input with matching id", "c": "The parent fieldset only", "d": "CSS class name"}, "b",
         "Matching for and id links the label to its input for clicking and accessibility.",
         "Forms", "Accessibility", "easy", None),
        ("Which tag defines a table header cell?",
         {"a": "<td>", "b": "<thead>", "c": "<th>", "d": "<trh>"}, "c",
         "<th> represents a header cell and defaults to bold, centered text.",
         "Tables", "Structure", "easy", None),
        ("Which meta tag helps make a webpage responsive on mobile screens?",
         {"a": "charset", "b": "viewport", "c": "description", "d": "robots"}, "b",
         "The viewport meta tag sets width=device-width so layouts scale properly on phones.",
         "Document Head", "Responsive", "medium", None),
        ("Which HTTP method should a form use when submitting passwords?",
         {"a": "GET", "b": "POST", "c": "HEAD", "d": "OPTIONS"}, "b",
         "POST sends form data in the request body instead of exposing it in the URL query string.",
         "Forms", "HTTP", "medium", None),
        ("What is the purpose of the 'defer' attribute on a <script> tag?",
         {"a": "Skip downloading the script", "b": "Run script after HTML parsing completes", "c": "Execute script inline immediately", "d": "Disable strict mode"}, "b",
         "Deferred scripts download in parallel and execute in order after the document is parsed.",
         "Performance", "Scripts", "medium", None),
        ("Which element represents self-contained content like a blog post?",
         {"a": "<article>", "b": "<span>", "c": "<div class='box'>", "d": "<br>"}, "a",
         "<article> wraps independent, reusable content units.",
         "Semantic HTML", "Layout", "medium", None),
        ("Which attribute disables a button or input so it cannot be submitted or clicked?",
         {"a": "readonly", "b": "hidden", "c": "disabled", "d": "static"}, "c",
         "disabled prevents interaction and excludes form controls from submission.",
         "Forms", "Attributes", "hard", None),
    ],
    "CSS": [
        ("Which CSS property controls the space inside an element's border?",
         {"a": "margin", "b": "padding", "c": "gap", "d": "outline"}, "b",
         "Padding sits between content and border; margin sits outside the border.",
         "Box Model", "Spacing", "easy", None),
        ("Which display value activates Flexbox layout on a container?",
         {"a": "display: inline", "b": "display: flex", "c": "display: float", "d": "display: block"}, "b",
         "display: flex turns direct children into flex items arranged along a main axis.",
         "Flexbox", "Basics", "easy", "https://developer.mozilla.org/en-US/docs/Web/CSS/CSS_flexible_box_layout"),
        ("In CSS Grid, which unit distributes available remaining space proportionally?",
         {"a": "px", "b": "fr", "c": "em", "d": "vh"}, "b",
         "The fractional unit (fr) shares leftover grid container space proportionally.",
         "Grid", "Units", "medium", None),
        ("Which selector targets all direct child <p> elements inside a <div>?",
         {"a": "div p", "b": "div > p", "c": "div + p", "d": "div ~ p"}, "b",
         "The child combinator (>) matches only direct children, not deeper descendants.",
         "Selectors", "Combinators", "medium", None),
        ("Which property centers flex items along the cross axis?",
         {"a": "justify-content", "b": "align-items", "c": "flex-wrap", "d": "place-self"}, "b",
         "align-items controls cross-axis alignment; justify-content controls the main axis.",
         "Flexbox", "Alignment", "easy", None),
        ("What does box-sizing: border-box do?",
         {"a": "Adds extra margin outside", "b": "Includes padding and border in width/height", "c": "Removes element borders", "d": "Centers text vertically"}, "b",
         "border-box makes layout sizing predictable by folding padding and border inside width/height.",
         "Box Model", "Sizing", "medium", None),
        ("Which selector has the HIGHEST specificity?",
         {"a": "p", "b": ".card", "c": "#header", "d": "div p"}, "c",
         "ID selectors (#header) outweigh class selectors (.card) and element selectors (p).",
         "Specificity", "Cascade", "medium", None),
        ("Which CSS feature applies styles conditionally by screen width?",
         {"a": "@media query", "b": "@keyframes", "c": "@import", "d": "@font-face"}, "a",
         "Media queries let layouts adapt smoothly across desktop, tablet, and mobile viewports.",
         "Responsive", "Media Queries", "easy", None),
        ("What is the default position value for HTML elements?",
         {"a": "relative", "b": "absolute", "c": "static", "d": "fixed"}, "c",
         "Elements start as static and follow normal document flow.",
         "Positioning", "Basics", "easy", None),
        ("How do you declare a CSS custom property (variable) on :root?",
         {"a": "$brand: blue;", "b": "--brand: blue;", "c": "@brand: blue;", "d": "var(brand): blue;"}, "b",
         "CSS variables begin with -- and are read using var(--brand).",
         "Variables", "Syntax", "hard", None),
    ],
    "JavaScript": [
        ("Which keyword declares a block-scoped variable that cannot be reassigned?",
         {"a": "var", "b": "let", "c": "const", "d": "static"}, "c",
         "const prevents reassignment of the binding while staying block-scoped.",
         "Basics", "Variables", "easy", None),
        ("What does strict equality (===) compare?",
         {"a": "Value only", "b": "Type only", "c": "Both value and type", "d": "Memory address only"}, "c",
         "=== avoids implicit type coercion, unlike ==.",
         "Operators", "Equality", "easy", None),
        ("Which array method creates a new array by transforming every element?",
         {"a": "forEach()", "b": "map()", "c": "push()", "d": "splice()"}, "b",
         "map() returns a new array of the same length containing transformed results.",
         "Arrays", "Methods", "easy", None),
        ("Which DOM method selects the first element matching a CSS selector?",
         {"a": "getElementById()", "b": "querySelector()", "c": "querySelectorAll()", "d": "getElementsByTag()"}, "b",
         "querySelector() returns the first matching Element or null.",
         "DOM", "Selection", "easy", None),
        ("What does JSON.parse() convert?",
         {"a": "JS object to JSON string", "b": "JSON string to JS value", "c": "HTML string to DOM", "d": "Array to CSV"}, "b",
         "JSON.parse() parses a JSON string into JavaScript objects/arrays.",
         "JSON", "Parsing", "medium", None),
        ("What is returned by fetch() in modern browsers?",
         {"a": "A raw HTML string", "b": "A Promise resolving to a Response", "c": "A synchronous object", "d": "A WebSocket"}, "b",
         "fetch() is asynchronous and returns a Promise.",
         "Async", "Fetch API", "medium", None),
        ("Which method stops a form's default page reload inside a submit listener?",
         {"a": "event.stopPropagation()", "b": "event.preventDefault()", "c": "event.cancelForm()", "d": "return null"}, "b",
         "preventDefault() cancels the browser's default form submission or link navigation.",
         "DOM", "Events", "medium", None),
        ("What does Array.prototype.filter() return?",
         {"a": "A boolean", "b": "Only the first matching item", "c": "A new array of items passing the test", "d": "The mutated original array length"}, "c",
         "filter() returns a new array keeping elements for which the callback returns truthy.",
         "Arrays", "Methods", "medium", None),
        ("Which keyword pauses an async function until a Promise settles?",
         {"a": "pause", "b": "yield", "c": "await", "d": "defer"}, "c",
         "await can only be used inside async functions (or ES modules) to wait on a Promise.",
         "Async", "Async/Await", "medium", None),
        ("Why is arrow function 'this' different from a regular function?",
         {"a": "It creates a new global object", "b": "It lexically inherits 'this' from outer scope", "c": "It always equals window.document", "d": "It cannot be used inside classes"}, "b",
         "Arrow functions do not bind their own 'this'; they capture the surrounding scope's 'this'.",
         "Functions", "Scope", "hard", None),
    ],
    "Flask": [
        ("Which decorator binds a URL path to a Flask view function?",
         {"a": "@app.url()", "b": "@app.route()", "c": "@app.path()", "d": "@app.bind()"}, "b",
         "@app.route('/path') registers the function to handle requests to that URL.",
         "Routing", "Basics", "easy", "https://flask.palletsprojects.com/"),
        ("Which HTTP status code indicates a new resource was created?",
         {"a": "200 OK", "b": "201 Created", "c": "204 No Content", "d": "400 Bad Request"}, "b",
         "201 Created confirms success and that a new resource was created on the server.",
         "HTTP & REST", "Status Codes", "easy", "https://developer.mozilla.org/en-US/docs/Web/HTTP/Status/201"),
        ("Which Flask helper renders a Jinja2 HTML template file?",
         {"a": "send_html()", "b": "render_template()", "c": "load_view()", "d": "jsonify()"}, "b",
         "render_template() loads files from the templates/ folder and injects context variables.",
         "Templates", "Jinja2", "easy", None),
        ("What is the main purpose of Flask Blueprints?",
         {"a": "Compile Python to JS", "b": "Organize routes into modular components", "c": "Encrypt passwords", "d": "Replace PostgreSQL"}, "b",
         "Blueprints let teams split routes cleanly across separate modules/folders.",
         "Architecture", "Blueprints", "easy", None),
        ("Which object holds the incoming form data of a POST request?",
         {"a": "request.args", "b": "request.form", "c": "request.cookies", "d": "session.data"}, "b",
         "request.form reads POST form fields; request.args reads URL query parameters.",
         "Requests", "Forms", "medium", None),
        ("Why do we use db.create_all() inside app.app_context()?",
         {"a": "SQLAlchemy needs the active Flask app config", "b": "It speeds up HTML rendering", "c": "It clears browser cookies", "d": "It creates Git branches"}, "a",
         "Outside a request, Flask-SQLAlchemy needs an application context to know which DB URI to use.",
         "SQLAlchemy", "App Context", "medium", None),
        ("Which Flask function returns a valid JSON HTTP response?",
         {"a": "to_json()", "b": "jsonify()", "c": "render_json()", "d": "dump_http()"}, "b",
         "jsonify() serializes Python data and sets Content-Type: application/json.",
         "HTTP & REST", "Responses", "easy", None),
        ("Why should SECRET_KEY live in .env instead of GitHub?",
         {"a": "GitHub blocks all Python strings", "b": "It signs session cookies and CSRF tokens", "c": "Flask refuses keys in config.py", "d": "It speeds up SQL queries"}, "b",
         "Anyone with SECRET_KEY can forge session cookies and bypass login/CSRF protections.",
         "Security", "Config", "medium", None),
        ("Which status code means logged in, but forbidden due to missing role?",
         {"a": "401 Unauthorized", "b": "403 Forbidden", "c": "404 Not Found", "d": "500 Server Error"}, "b",
         "403 Forbidden indicates the user is known but lacks permission for the resource.",
         "HTTP & REST", "Status Codes", "medium", None),
        ("Why does Render need '-w 1' for Flask-SocketIO without Redis?",
         {"a": "Python cannot run 2 files", "b": "Multiple workers split room connections across processes", "c": "Bootstrap only supports 1 worker", "d": "PostgreSQL rejects 2 connections"}, "b",
         "Without a shared message queue like Redis, keeping 1 worker ensures all clients share one in-memory Socket.IO room hub.",
         "Deployment", "Socket.IO", "hard", None),
    ],
}


def seed():
    app = create_app()
    with app.app_context():
        # 1. Demo users
        users = {}
        for username, email, password, role in DEMO_USERS:
            user = User.query.filter_by(email=email).first()
            if not user:
                user = User(username=username, email=email, role=role)
                user.set_password(password)
                db.session.add(user)
                db.session.flush()
            users[role if role != "student" else username] = user

        admin = users["admin"]

        # 2. Exam: GATE CS
        exam = Exam.query.filter_by(name="GATE CS").first()
        if not exam:
            exam = Exam(
                name="GATE CS",
                description="Graduate Aptitude Test in Engineering — Computer Science sample catalogue.",
                syllabus_text="Programming & Data Structures, Algorithms, DBMS, OS, Computer Networks, Web Basics.",
                exam_format="Multiple Choice Questions (MCQ) — Practice Mode",
                target_date=date.today() + timedelta(days=45),
                status="published",
                created_by=admin.id,
            )
            db.session.add(exam)
            db.session.flush()

        # 3. Subject: Full Stack Development
        subject = Subject.query.filter_by(name="Full Stack Development").first()
        if not subject:
            subject = Subject(
                exam_id=exam.id,
                name="Full Stack Development",
                description="Core web development modules covering HTML, CSS, JavaScript, and Flask.",
                status="published",
                created_by=admin.id,
            )
            db.session.add(subject)
            db.session.flush()

        # 4. Modules + 40 questions + 4 official quizzes
        for order, (mod_name, q_list) in enumerate(SAMPLE_QUESTIONS.items(), start=1):
            module = Module.query.filter_by(subject_id=subject.id, name=mod_name).first()
            if not module:
                module = Module(
                    subject_id=subject.id,
                    name=mod_name,
                    description=f"Official {mod_name} assessment module.",
                    display_order=order,
                    is_required=True,
                    pass_threshold=60.0,
                    status="published",
                )
                db.session.add(module)
                db.session.flush()

            quiz_title = f"{mod_name} Fundamentals Quiz"
            quiz = Quiz.query.filter_by(title=quiz_title).first()
            if not quiz:
                quiz = Quiz(
                    title=quiz_title,
                    description=f"Official module assessment for {mod_name}. Pass threshold: 60%.",
                    exam_id=exam.id,
                    subject_id=subject.id,
                    module_id=module.id,
                    quiz_type="official",
                    is_competitive=True,
                    allow_confidence=True,
                    randomize_questions=True,
                    randomize_options=True,
                    time_limit_seconds=600,
                    status="published",
                    created_by=admin.id,
                )
                db.session.add(quiz)
                db.session.flush()

            for q_order, (q_text, opts, ans, expl, topic, subtopic, diff, link) in enumerate(q_list, start=1):
                c_hash = make_content_hash(q_text, opts)
                question = Question.query.filter_by(content_hash=c_hash).first()
                if not question:
                    question = Question(
                        exam_id=exam.id,
                        subject_id=subject.id,
                        module_id=module.id,
                        topic=topic,
                        subtopic=subtopic,
                        question_text=q_text,
                        options=opts,
                        correct_answer=ans,
                        explanation=expl,
                        difficulty=diff,
                        marks=1.0,
                        review_link=link,
                        source=link,
                        content_hash=c_hash,
                        status="published",
                        created_by=admin.id,
                    )
                    db.session.add(question)
                    db.session.flush()

                exists_link = QuizQuestion.query.filter_by(quiz_id=quiz.id, question_id=question.id).first()
                if not exists_link:
                    db.session.add(QuizQuestion(quiz_id=quiz.id, question_id=question.id, display_order=q_order))

        # 5. Achievements (14 seeded badges)
        for code, name, desc, category, icon in ACHIEVEMENTS:
            if not Achievement.query.filter_by(code=code).first():
                db.session.add(
                    Achievement(code=code, name=name, description=desc, category=category, icon=icon)
                )
        db.session.flush()

        # 6. Demo practice sets (CustomQuizCollection) for testing both students
        s1 = users["student1"]
        s2 = users["student2"]
        mods_by_name = {
            m.name: m for m in Module.query.filter_by(subject_id=subject.id).all()
        }
        quizzes_by_mod = {
            q.module_id: q for q in Quiz.query.filter_by(subject_id=subject.id, quiz_type="official").all()
        }

        demo_collections = [
            (s1, "HTML + CSS Starter Pack", ["HTML", "CSS"], None, 10),
            (s1, "JavaScript Deep Dive", ["JavaScript"], "medium", 8),
            (s1, "Flask Quick Revision", ["Flask"], None, 10),
            (s2, "Frontend Combo (HTML + JS)", ["HTML", "JavaScript"], None, 12),
            (s2, "Hard Questions Mix", ["HTML", "CSS", "JavaScript", "Flask"], "hard", 5),
        ]
        for owner, cname, mnames, diff, qcount in demo_collections:
            if not CustomQuizCollection.query.filter_by(user_id=owner.id, name=cname).first():
                db.session.add(
                    CustomQuizCollection(
                        user_id=owner.id,
                        subject_id=subject.id,
                        exam_id=exam.id,
                        name=cname,
                        module_ids=[mods_by_name[n].id for n in mnames if n in mods_by_name],
                        difficulty_filter=diff,
                        question_count=qcount,
                    )
                )

        # 7. Demo quiz scores, module progress, leaderboards & badges (only if student has no attempts yet)
        sample_results = [
            (s1, {"HTML": 80.0, "CSS": 70.0, "JavaScript": 50.0}, 2),
            (s2, {"HTML": 90.0, "CSS": 80.0, "JavaScript": 75.0, "Flask": 85.0}, 7),
        ]
        for student, score_map, streak_val in sample_results:
            if QuizAttempt.query.filter_by(user_id=student.id).first():
                continue
            total_pts = 0
            last_attempt_id = None
            for mod_name, acc in score_map.items():
                mod = mods_by_name.get(mod_name)
                quiz = quizzes_by_mod.get(mod.id) if mod else None
                if not mod or not quiz:
                    continue
                pts = round(acc)
                attempt = QuizAttempt(
                    user_id=student.id,
                    quiz_id=quiz.id,
                    quiz_version=quiz.version,
                    source_type="official_quiz",
                    is_competitive=True,
                    status="submitted",
                    submitted_at=utcnow(),
                    score=acc / 10.0,
                    max_score=10.0,
                    accuracy_pct=acc,
                    points_awarded=pts,
                    time_taken_seconds=240,
                )
                db.session.add(attempt)
                db.session.flush()
                update_module_progress(attempt.id)
                total_pts += pts
                last_attempt_id = attempt.id

            student.total_points = total_pts
            student.current_streak = streak_val
            student.longest_streak = max(student.longest_streak, streak_val)
            student.last_study_date = date.today()
            db.session.commit()
            if last_attempt_id:
                evaluate_achievements(last_attempt_id)

        db.session.commit()
        print("Seed complete!")
        print(f"  Users:          {User.query.count()}")
        print(f"  Exams:          {Exam.query.count()}")
        print(f"  Subjects:       {Subject.query.count()}")
        print(f"  Modules:        {Module.query.count()}")
        print(f"  Questions:      {Question.query.count()}")
        print(f"  Quizzes:        {Quiz.query.count()}")
        print(f"  Achievements:   {Achievement.query.count()}")
        print(f"  Custom Sets:    {CustomQuizCollection.query.count()}")
        print(f"  Demo Attempts:  {QuizAttempt.query.count()}")
        print(f"  ModuleProgress: {ModuleProgress.query.count()}")


if __name__ == "__main__":
    seed()
