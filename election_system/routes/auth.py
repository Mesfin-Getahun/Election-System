from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user
from werkzeug.security import check_password_hash

from election_system.extensions import db
from election_system.forms import save_upload, validate_voter_registration
from election_system.models import Admin, Election, Voter
from election_system.services import create_log, generate_voter_code


auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/home")
def home():
    elections = Election.query.filter_by(is_active=True).order_by(Election.start_date.asc()).all()
    return render_template("home.html", elections=elections)


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        full_name = request.form.get("full_name", "")
        phone = request.form.get("phone", "")
        national_id = request.form.get("national_id", "")
        photo = request.files.get("photo")

        errors = validate_voter_registration(full_name, phone, national_id, photo)
        if Voter.query.filter_by(phone=phone.strip()).first():
            errors.append("This phone number is already registered.")
        if Voter.query.filter_by(national_id=national_id.strip()).first():
            errors.append("This national ID is already registered.")

        if errors:
            for error in errors:
                flash(error, "danger")
            return render_template("auth/register.html")

        photo_path = save_upload(photo, "voter")
        voter = Voter(
            voter_code=generate_voter_code(),
            full_name=full_name.strip(),
            phone=phone.strip(),
            national_id=national_id.strip(),
            photo_path=photo_path,
        )
        db.session.add(voter)
        db.session.commit()
        flash(
            f"Registration submitted. Your voter ID is {voter.voter_code}. Wait for admin approval.",
            "success",
        )
        return redirect(url_for("auth.voter_login"))

    return render_template("auth/register.html")


@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    if current_user.is_authenticated and getattr(current_user, "role", None) == "admin":
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        admin = Admin.query.filter_by(username=username).first()
        if not admin or not check_password_hash(admin.password_hash, password):
            create_log("failed_login", "Failed admin login attempt.", actor=username or "unknown")
            flash("Invalid admin credentials.", "danger")
            return render_template("auth/admin_login.html")

        login_user(admin, remember=False)
        flash("Welcome back, admin.", "success")
        return redirect(url_for("admin.dashboard"))

    return render_template("auth/admin_login.html")


@auth_bp.route("/voter/login", methods=["GET", "POST"])
def voter_login():
    if current_user.is_authenticated and getattr(current_user, "role", None) == "voter":
        return redirect(url_for("voter.dashboard"))

    if request.method == "POST":
        voter_code = request.form.get("voter_code", "").strip()
        voter = Voter.query.filter_by(voter_code=voter_code).first()
        if not voter:
            create_log("failed_login", "Unknown voter login attempt.", actor=voter_code or "unknown")
            flash("Invalid voter ID.", "danger")
            return render_template("auth/voter_login.html")
        if voter.status != "approved":
            create_log(
                "suspicious_activity",
                f"Blocked login by voter {voter.voter_code} with status {voter.status}.",
                actor=voter.voter_code,
            )
            flash("Your account is not approved for voting.", "warning")
            return render_template("auth/voter_login.html")
        if voter.has_voted:
            create_log(
                "suspicious_activity",
                f"Login denied after completed vote for voter {voter.voter_code}.",
                actor=voter.voter_code,
            )
            flash("You have already voted. Further login is disabled.", "warning")
            return render_template("auth/voter_login.html")

        voter.last_login_at = datetime.utcnow()
        db.session.commit()
        login_user(voter, remember=False)
        flash("Login successful.", "success")
        return redirect(url_for("voter.dashboard"))

    return render_template("auth/voter_login.html")


@auth_bp.route("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    flash("You have been logged out.", "info")
    return redirect(url_for("auth.home"))
