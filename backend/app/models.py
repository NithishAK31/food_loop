"""
SQLAlchemy ORM models for the FoodLoop application.

These models represent the core tables in the MySQL database:

- ``User``: Accounts for donors, NGOs, and volunteers. Each user has a role
  indicating how they interact with the system. Location fields (state and
  district) enable efficient filtering when matching donors with NGOs and
  volunteers.

- ``Food``: Represents a batch of surplus food posted by a donor. Foods are
  associated with the donating user and include basic metadata such as
  description, quantity, expiry date, and location. The ``available`` flag
  controls whether the food is currently visible to NGOs.

- ``Request``: An NGO's request for a specific food item. Requests track
  status transitions (e.g. requested, accepted, rejected) as well as
  timestamps for auditing. When a donor accepts a request, the food is
  automatically marked unavailable.

- ``VolunteerAssignment``: Links a request to a volunteer who will handle
  collection and delivery. Assignments also track status transitions
  (assigned, collected, delivered) and timestamps for each milestone.

The models use enumeration types to ensure valid status and role values.
"""

import enum
from datetime import datetime, date

from sqlalchemy import (
    Column,
    Integer,
    String,
    Boolean,
    Date,
    DateTime,
    Enum,
    ForeignKey,
)
from sqlalchemy.orm import relationship

from .database import Base


class Role(str, enum.Enum):
    """Defines the three user roles supported by FoodLoop."""

    donor = "donor"
    ngo = "ngo"
    volunteer = "volunteer"


class User(Base):
    """
    User accounts for donors, NGOs, and volunteers.

    The ``role`` field determines what actions a user can perform. Volunteers
    have an ``available`` flag used by NGOs to assign collections only to
    volunteers who have opted-in.
    """

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(120), unique=True, index=True, nullable=False)
    hashed_password = Column(String(128), nullable=False)
    role = Column(Enum(Role), nullable=False)
    state = Column(String(50), nullable=False)
    district = Column(String(50), nullable=False)
    available = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    foods = relationship("Food", back_populates="donor")
    requests = relationship("Request", back_populates="ngo")
    assignments = relationship("VolunteerAssignment", back_populates="volunteer")


class Food(Base):
    """
    A batch of surplus food donated by a user in the ``donor`` role.
    """

    __tablename__ = "foods"

    id = Column(Integer, primary_key=True, index=True)
    donor_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    description = Column(String(255), nullable=False)
    quantity = Column(String(50), nullable=False)
    expiry_date = Column(Date, nullable=False)
    state = Column(String(50), nullable=False)
    district = Column(String(50), nullable=False)
    available = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    donor = relationship("User", back_populates="foods")
    requests = relationship("Request", back_populates="food")


class RequestStatus(str, enum.Enum):
    """Possible statuses for a request."""

    requested = "requested"
    accepted = "accepted"
    rejected = "rejected"
    cancelled = "cancelled"
    collected = "collected"
    delivered = "delivered"


class Request(Base):
    """
    An NGO's request for a specific food item.
    """

    __tablename__ = "requests"

    id = Column(Integer, primary_key=True, index=True)
    food_id = Column(Integer, ForeignKey("foods.id"), nullable=False)
    ngo_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(Enum(RequestStatus), default=RequestStatus.requested, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    food = relationship("Food", back_populates="requests")
    ngo = relationship("User", back_populates="requests")
    assignment = relationship("VolunteerAssignment", back_populates="request", uselist=False)


class VolunteerAssignmentStatus(str, enum.Enum):
    """Possible statuses for a volunteer assignment."""

    assigned = "assigned"
    collected = "collected"
    delivered = "delivered"


class VolunteerAssignment(Base):
    """
    Associates a ``Request`` with a volunteer. Tracks the handover and delivery
    milestones along with timestamps.
    """

    __tablename__ = "assignments"

    id = Column(Integer, primary_key=True, index=True)
    request_id = Column(Integer, ForeignKey("requests.id"), nullable=False)
    volunteer_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    status = Column(
        Enum(VolunteerAssignmentStatus),
        default=VolunteerAssignmentStatus.assigned,
        nullable=False,
    )
    assigned_at = Column(DateTime, default=datetime.utcnow)
    collected_at = Column(DateTime, nullable=True)
    delivered_at = Column(DateTime, nullable=True)

    # Relationships
    request = relationship("Request", back_populates="assignment")
    volunteer = relationship("User", back_populates="assignments")