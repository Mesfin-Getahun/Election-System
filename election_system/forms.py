import re
import uuid
from datetime import datetime
from pathlib import Path

from flask import current_app
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from election_system.services import allowed_file


ID_PATTERN = re.compile(r"^R/\d{4}/\d{2}$")
PHONE_PATTERN = re.compile(r"^\+?\d{9,15}$")


def validate_voter_registration(full_name, phone, national_id, photo):
    errors = []
    if len(full_name.strip()) < 3:
        errors.append("Full name must be at least 3 characters long.")
    if not PHONE_PATTERN.match(phone.strip()):
        errors.append("Phone number must contain 9 to 15 digits and may start with +.")
    if not ID_PATTERN.match(national_id.strip()):
        errors.append("National ID must follow the format R/XXXX/45.")
    if not isinstance(photo, FileStorage) or not photo.filename:
        errors.append("A voter photo is required.")
    elif not allowed_file(photo.filename):
        errors.append("Photo must be a JPG, JPEG, PNG, or GIF file.")
    return errors


def validate_election_form(title, start_date, end_date):
    errors = []
    if len(title.strip()) < 3:
        errors.append("Election title must be at least 3 characters long.")
    try:
        start = datetime.strptime(start_date, "%Y-%m-%dT%H:%M")
        end = datetime.strptime(end_date, "%Y-%m-%dT%H:%M")
    except ValueError:
        errors.append("Start date and end date are required.")
        return errors, None, None
    if end <= start:
        errors.append("End date must be later than start date.")
    return errors, start, end


def validate_candidate_form(name, photo):
    errors = []
    if len(name.strip()) < 2:
        errors.append("Candidate name must be at least 2 characters long.")
    if not isinstance(photo, FileStorage) or not photo.filename:
        errors.append("Candidate photo is required.")
    elif not allowed_file(photo.filename):
        errors.append("Candidate photo must be a JPG, JPEG, PNG, or GIF file.")
    return errors


def save_upload(file_storage, prefix):
    filename = secure_filename(file_storage.filename)
    extension = Path(filename).suffix.lower()
    new_name = f"{prefix}_{uuid.uuid4().hex}{extension}"
    upload_dir = Path(current_app.config["UPLOAD_FOLDER"])
    file_storage.save(upload_dir / new_name)
    return f"uploads/{new_name}"
