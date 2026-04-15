from datetime import datetime

from flask_login import UserMixin
from sqlalchemy import UniqueConstraint

from election_system.extensions import db


class Admin(UserMixin, db.Model):
    __tablename__ = "admin"

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), nullable=False, unique=True)
    password_hash = db.Column(db.String(255), nullable=False)
    logo_path = db.Column(db.String(255))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    def get_id(self):
        return f"admin:{self.id}"

    @property
    def role(self):
        return "admin"


class Voter(UserMixin, db.Model):
    __tablename__ = "voters"

    id = db.Column(db.Integer, primary_key=True)
    voter_code = db.Column(db.String(6), nullable=False, unique=True, index=True)
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(20), nullable=False, unique=True)
    national_id = db.Column(db.String(20), nullable=False, unique=True)
    photo_path = db.Column(db.String(255), nullable=False)
    status = db.Column(db.String(20), default="pending", nullable=False)
    has_voted = db.Column(db.Boolean, default=False, nullable=False)
    approved_at = db.Column(db.DateTime)
    registered_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_login_at = db.Column(db.DateTime)

    votes = db.relationship("Vote", back_populates="voter", cascade="all, delete-orphan")

    def get_id(self):
        return f"voter:{self.id}"

    @property
    def role(self):
        return "voter"


class Election(db.Model):
    __tablename__ = "elections"

    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    description = db.Column(db.Text)
    start_date = db.Column(db.DateTime, nullable=False)
    end_date = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False
    )

    candidates = db.relationship(
        "Candidate", back_populates="election", cascade="all, delete-orphan"
    )
    votes = db.relationship("Vote", back_populates="election", cascade="all, delete-orphan")


class Candidate(db.Model):
    __tablename__ = "candidates"

    id = db.Column(db.Integer, primary_key=True)
    election_id = db.Column(db.Integer, db.ForeignKey("elections.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    manifesto = db.Column(db.Text)
    photo_path = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    election = db.relationship("Election", back_populates="candidates")
    votes = db.relationship("Vote", back_populates="candidate")


class Vote(db.Model):
    __tablename__ = "votes"
    __table_args__ = (UniqueConstraint("voter_id", "election_id", name="uq_voter_election"),)

    id = db.Column(db.Integer, primary_key=True)
    voter_id = db.Column(db.Integer, db.ForeignKey("voters.id"), nullable=False)
    election_id = db.Column(db.Integer, db.ForeignKey("elections.id"), nullable=False)
    candidate_id = db.Column(db.Integer, db.ForeignKey("candidates.id"), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    voter = db.relationship("Voter", back_populates="votes")
    election = db.relationship("Election", back_populates="votes")
    candidate = db.relationship("Candidate", back_populates="votes")


class Log(db.Model):
    __tablename__ = "logs"

    id = db.Column(db.Integer, primary_key=True)
    event_type = db.Column(db.String(50), nullable=False)
    description = db.Column(db.Text, nullable=False)
    ip_address = db.Column(db.String(45))
    actor = db.Column(db.String(120))
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
