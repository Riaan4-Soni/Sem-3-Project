from flask import Flask, render_template
from flask_login import LoginManager
from flask_sqlalchemy import SQLAlchemy
from flask_wtf.csrf import CSRFProtect

from app.config import Config

db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

login_manager.login_view = "auth.login"
login_manager.login_message = "Please log in to access this page."
login_manager.login_message_category = "warning"


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Initialize shared extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Import all 19 models so SQLAlchemy resolves every foreign key cleanly
    from app import models  # noqa: F401
    from app.models import User

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    # Register the 4 Blueprints (Shared + M1 + M2 + M3)
    from app.auth.routes import auth_bp
    from app.admin.routes import admin_bp
    from app.learning.routes import learning_bp
    from app.community.routes import community_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(learning_bp)
    app.register_blueprint(community_bp)

    # Home landing page
    @app.route("/")
    def index():
        return render_template("index.html")

    # Simple friendly error pages
    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("error.html", code=403, message="You do not have permission to view this page."), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("error.html", code=404, message="The page you are looking for was not found."), 404

    # Create any missing tables automatically (no Alembic needed for this project)
    if app.config.get("AUTO_CREATE_TABLES", True):
        with app.app_context():
            db.create_all()

    return app
