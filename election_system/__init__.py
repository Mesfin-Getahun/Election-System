from pathlib import Path

from flask import Flask, redirect, url_for

from config import Config
from election_system.extensions import db, login_manager
from election_system.models import Admin
from election_system.routes.admin import admin_bp
from election_system.routes.auth import auth_bp
from election_system.routes.voter import voter_bp
from election_system.services import ensure_directories, seed_default_admin


def create_app():
    project_root = Path(__file__).resolve().parent.parent
    app = Flask(
        __name__,
        instance_relative_config=True,
        template_folder=str(project_root / "templates"),
        static_folder=str(project_root / "static"),
    )
    app.config.from_object(Config)

    Path(app.instance_path).mkdir(parents=True, exist_ok=True)
    ensure_directories(app)

    db.init_app(app)
    login_manager.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(voter_bp)

    @login_manager.user_loader
    def load_user(user_id):
        role, _, raw_id = user_id.partition(":")
        if not raw_id.isdigit():
            return None
        if role == "admin":
            return db.session.get(Admin, int(raw_id))
        from election_system.models import Voter

        if role == "voter":
            return db.session.get(Voter, int(raw_id))
        return None

    @app.context_processor
    def inject_settings():
        admin = Admin.query.first()
        return {"system_admin": admin}

    @app.route("/")
    def index():
        return redirect(url_for("auth.home"))

    with app.app_context():
        db.create_all()
        seed_default_admin()

    return app
