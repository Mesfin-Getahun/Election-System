import random
from pathlib import Path

from flask import current_app, request
from werkzeug.security import generate_password_hash

from election_system.extensions import db
from election_system.models import Admin, Log, Voter


def ensure_directories(app):
    Path(app.config["UPLOAD_FOLDER"]).mkdir(parents=True, exist_ok=True)


def seed_default_admin():
    if Admin.query.first():
        return
    admin = Admin(
        username="admin",
        password_hash=generate_password_hash("admin123"),
    )
    db.session.add(admin)
    db.session.commit()


def generate_voter_code():
    while True:
        code = f"{random.randint(100000, 999999)}"
        if not Voter.query.filter_by(voter_code=code).first():
            return code


def create_log(event_type, description, actor=None):
    log = Log(
        event_type=event_type,
        description=description,
        actor=actor,
        ip_address=request.headers.get("X-Forwarded-For", request.remote_addr),
    )
    db.session.add(log)
    db.session.commit()


def allowed_file(filename):
    if "." not in filename:
        return False
    ext = filename.rsplit(".", 1)[1].lower()
    return ext in current_app.config["ALLOWED_IMAGE_EXTENSIONS"]
