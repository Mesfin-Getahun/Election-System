import random
from datetime import datetime

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, logout_user

from election_system.decorators import voter_required
from election_system.extensions import db
from election_system.models import Candidate, Election, Vote
from election_system.services import create_log


voter_bp = Blueprint("voter", __name__, url_prefix="/voter")


@voter_bp.route("/dashboard")
@voter_required
def dashboard():
    elections = Election.query.filter_by(is_active=True).order_by(Election.start_date.asc()).all()
    voted_election_ids = {vote.election_id for vote in current_user.votes}
    return render_template(
        "voter/dashboard.html", elections=elections, voted_election_ids=voted_election_ids
    )


@voter_bp.route("/elections/<int:election_id>", methods=["GET", "POST"])
@voter_required
def election_detail(election_id):
    election = db.session.get(Election, election_id)
    if not election or not election.is_active:
        flash("Election is not available.", "warning")
        return redirect(url_for("voter.dashboard"))
    now = datetime.utcnow()
    if now < election.start_date or now > election.end_date:
        flash("This election is not open for voting right now.", "warning")
        return redirect(url_for("voter.dashboard"))

    existing_vote = Vote.query.filter_by(voter_id=current_user.id, election_id=election.id).first()
    if existing_vote:
        flash("You have already voted in this election.", "warning")
        return redirect(url_for("voter.dashboard"))

    candidates = list(election.candidates)
    random.shuffle(candidates)

    if request.method == "POST":
        candidate_id = request.form.get("candidate_id", type=int)
        candidate = db.session.get(Candidate, candidate_id)
        if not candidate or candidate.election_id != election.id:
            create_log(
                "suspicious_activity",
                f"Voter {current_user.voter_code} tried to vote for invalid candidate {candidate_id}.",
                actor=current_user.voter_code,
            )
            flash("Invalid candidate selected.", "danger")
            return redirect(url_for("voter.election_detail", election_id=election.id))

        if current_user.has_voted:
            create_log(
                "suspicious_activity",
                f"Voter {current_user.voter_code} attempted another vote after completion.",
                actor=current_user.voter_code,
            )
            flash("You have already completed voting.", "warning")
            return redirect(url_for("auth.logout"))

        vote = Vote(voter_id=current_user.id, election_id=election.id, candidate_id=candidate.id)
        current_user.has_voted = True
        db.session.add(vote)
        db.session.commit()
        logout_user()
        flash("Your vote has been recorded securely. You are now logged out.", "success")
        return redirect(url_for("auth.voter_login"))

    return render_template("voter/election_detail.html", election=election, candidates=candidates)
