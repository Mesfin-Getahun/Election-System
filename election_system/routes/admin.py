from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from sqlalchemy import func
from werkzeug.security import check_password_hash, generate_password_hash

from election_system.decorators import admin_required
from election_system.extensions import db
from election_system.forms import save_upload, validate_candidate_form, validate_election_form
from election_system.models import Admin, Candidate, Election, Log, Vote, Voter
from election_system.services import create_log


admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = {
        "pending_voters": Voter.query.filter_by(status="pending").count(),
        "approved_voters": Voter.query.filter_by(status="approved").count(),
        "active_elections": Election.query.filter_by(is_active=True).count(),
        "votes_cast": Vote.query.count(),
    }
    elections = Election.query.order_by(Election.created_at.desc()).all()
    pending_voters = Voter.query.filter_by(status="pending").order_by(Voter.registered_at.asc()).all()
    recent_logs = Log.query.order_by(Log.created_at.desc()).limit(8).all()
    return render_template(
        "admin/dashboard.html",
        stats=stats,
        elections=elections,
        pending_voters=pending_voters,
        recent_logs=recent_logs,
    )


@admin_bp.route("/voters/<int:voter_id>/approve", methods=["POST"])
@admin_required
def approve_voter(voter_id):
    voter = db.session.get(Voter, voter_id)
    if not voter:
        flash("Voter not found.", "danger")
        return redirect(url_for("admin.dashboard"))
    voter.status = "approved"
    voter.approved_at = datetime.utcnow()
    db.session.commit()
    flash(f"{voter.full_name} approved successfully.", "success")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/voters/<int:voter_id>/reject", methods=["POST"])
@admin_required
def reject_voter(voter_id):
    voter = db.session.get(Voter, voter_id)
    if not voter:
        flash("Voter not found.", "danger")
        return redirect(url_for("admin.dashboard"))
    voter.status = "rejected"
    db.session.commit()
    flash(f"{voter.full_name} was rejected.", "warning")
    return redirect(url_for("admin.dashboard"))


@admin_bp.route("/elections")
@admin_required
def elections():
    items = Election.query.order_by(Election.start_date.desc()).all()
    return render_template("admin/elections.html", elections=items)


@admin_bp.route("/elections/create", methods=["POST"])
@admin_required
def create_election():
    title = request.form.get("title", "")
    description = request.form.get("description", "")
    start_date = request.form.get("start_date", "")
    end_date = request.form.get("end_date", "")

    errors, start, end = validate_election_form(title, start_date, end_date)
    if errors:
        for error in errors:
            flash(error, "danger")
        return redirect(url_for("admin.elections"))

    election = Election(
        title=title.strip(),
        description=description.strip(),
        start_date=start,
        end_date=end,
        is_active=request.form.get("is_active") == "on",
    )
    db.session.add(election)
    db.session.commit()
    flash("Election created successfully.", "success")
    return redirect(url_for("admin.elections"))


@admin_bp.route("/elections/<int:election_id>/update", methods=["POST"])
@admin_required
def update_election(election_id):
    election = db.session.get(Election, election_id)
    if not election:
        flash("Election not found.", "danger")
        return redirect(url_for("admin.elections"))

    title = request.form.get("title", "")
    description = request.form.get("description", "")
    start_date = request.form.get("start_date", "")
    end_date = request.form.get("end_date", "")
    errors, start, end = validate_election_form(title, start_date, end_date)
    if errors:
        for error in errors:
            flash(error, "danger")
        return redirect(url_for("admin.elections"))

    election.title = title.strip()
    election.description = description.strip()
    election.start_date = start
    election.end_date = end
    election.is_active = request.form.get("is_active") == "on"
    db.session.commit()
    flash("Election updated successfully.", "success")
    return redirect(url_for("admin.elections"))


@admin_bp.route("/elections/<int:election_id>/delete", methods=["POST"])
@admin_required
def delete_election(election_id):
    election = db.session.get(Election, election_id)
    if not election:
        flash("Election not found.", "danger")
        return redirect(url_for("admin.elections"))
    db.session.delete(election)
    db.session.commit()
    flash("Election deleted successfully.", "info")
    return redirect(url_for("admin.elections"))


@admin_bp.route("/elections/<int:election_id>/candidates", methods=["GET", "POST"])
@admin_required
def manage_candidates(election_id):
    election = db.session.get(Election, election_id)
    if not election:
        flash("Election not found.", "danger")
        return redirect(url_for("admin.elections"))

    if request.method == "POST":
        name = request.form.get("name", "")
        manifesto = request.form.get("manifesto", "")
        photo = request.files.get("photo")
        errors = validate_candidate_form(name, photo)
        if errors:
            for error in errors:
                flash(error, "danger")
        else:
            candidate = Candidate(
                election_id=election.id,
                name=name.strip(),
                manifesto=manifesto.strip(),
                photo_path=save_upload(photo, "candidate"),
            )
            db.session.add(candidate)
            db.session.commit()
            flash("Candidate added successfully.", "success")
            return redirect(url_for("admin.manage_candidates", election_id=election.id))

    return render_template("admin/candidates.html", election=election)


@admin_bp.route("/candidates/<int:candidate_id>/delete", methods=["POST"])
@admin_required
def delete_candidate(candidate_id):
    candidate = db.session.get(Candidate, candidate_id)
    if not candidate:
        flash("Candidate not found.", "danger")
        return redirect(url_for("admin.elections"))
    election_id = candidate.election_id
    db.session.delete(candidate)
    db.session.commit()
    flash("Candidate deleted successfully.", "info")
    return redirect(url_for("admin.manage_candidates", election_id=election_id))


@admin_bp.route("/results")
@admin_required
def results():
    elections = Election.query.order_by(Election.start_date.desc()).all()
    results_map = {}
    for election in elections:
        rows = (
            db.session.query(Candidate.name, func.count(Vote.id))
            .outerjoin(Vote, Vote.candidate_id == Candidate.id)
            .filter(Candidate.election_id == election.id)
            .group_by(Candidate.id)
            .all()
        )
        total_votes = sum(count for _, count in rows)
        results_map[election.id] = {"rows": rows, "total_votes": total_votes}
    return render_template("admin/results.html", elections=elections, results_map=results_map)


@admin_bp.route("/logs")
@admin_required
def logs():
    entries = Log.query.order_by(Log.created_at.desc()).all()
    return render_template("admin/logs.html", logs=entries)


@admin_bp.route("/settings", methods=["GET", "POST"])
@admin_required
def settings():
    admin = Admin.query.first()
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        logo = request.files.get("logo")

        if not username:
            flash("Username is required.", "danger")
            return redirect(url_for("admin.settings"))
        existing_admin = Admin.query.filter(Admin.username == username, Admin.id != admin.id).first()
        if existing_admin:
            flash("That username is already in use.", "danger")
            return redirect(url_for("admin.settings"))
        if not check_password_hash(admin.password_hash, current_password):
            create_log(
                "failed_login",
                "Admin settings update blocked due to wrong password.",
                actor=admin.username,
            )
            flash("Current password is incorrect.", "danger")
            return redirect(url_for("admin.settings"))

        admin.username = username
        if new_password:
            if len(new_password) < 6:
                flash("New password must be at least 6 characters long.", "danger")
                return redirect(url_for("admin.settings"))
            admin.password_hash = generate_password_hash(new_password)
        if logo and logo.filename:
            from election_system.services import allowed_file

            if not allowed_file(logo.filename):
                flash("Logo must be a JPG, JPEG, PNG, or GIF file.", "danger")
                return redirect(url_for("admin.settings"))
            admin.logo_path = save_upload(logo, "logo")

        db.session.commit()
        flash("System settings updated successfully.", "success")
        return redirect(url_for("admin.settings"))

    return render_template("admin/settings.html", admin=admin)
