"""
Routes for volunteer operations.

Volunteers can toggle their availability, see their current assignments,
and update the status of those assignments as they collect and deliver
food on behalf of NGOs.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, security

router = APIRouter(prefix="/volunteer", tags=["volunteer"])


@router.post("/toggle")
def toggle_availability(
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> dict:
    """
    Toggle the volunteer's availability flag.
    """

    if current_user.role != models.Role.volunteer:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only volunteers can toggle availability")
    current_user.available = not current_user.available
    db.commit()
    return {"available": current_user.available}


@router.get("/assignments", response_model=list[schemas.VolunteerAssignmentOut])
def list_assignments(
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> list[schemas.VolunteerAssignmentOut]:
    """List all assignments for the current volunteer."""

    if current_user.role != models.Role.volunteer:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only volunteers can view assignments")
    assignments = db.query(models.VolunteerAssignment).filter(models.VolunteerAssignment.volunteer_id == current_user.id).all()
    return assignments


@router.post("/assignments/{assignment_id}/collect", response_model=schemas.VolunteerAssignmentOut)
def collect_food(
    assignment_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.VolunteerAssignmentOut:
    """
    Mark the assignment as collected.
    """

    assign = (
        db.query(models.VolunteerAssignment)
        .filter(models.VolunteerAssignment.id == assignment_id, models.VolunteerAssignment.volunteer_id == current_user.id)
        .first()
    )
    if not assign:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Assignment not found")
    assign.status = models.VolunteerAssignmentStatus.collected
    assign.collected_at = datetime.utcnow()
    # update the linked request status
    assign.request.status = models.RequestStatus.collected
    assign.request.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(assign)
    return assign


@router.post("/assignments/{assignment_id}/deliver", response_model=schemas.VolunteerAssignmentOut)
def deliver_food(
    assignment_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.VolunteerAssignmentOut:
    """
    Mark the assignment as delivered.
    """

    assign = (
        db.query(models.VolunteerAssignment)
        .filter(models.VolunteerAssignment.id == assignment_id, models.VolunteerAssignment.volunteer_id == current_user.id)
        .first()
    )
    if not assign or assign.status != models.VolunteerAssignmentStatus.collected:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Assignment not found or not collected")
    assign.status = models.VolunteerAssignmentStatus.delivered
    assign.delivered_at = datetime.utcnow()
    # update request status and free up the volunteer
    assign.request.status = models.RequestStatus.delivered
    assign.request.updated_at = datetime.utcnow()
    current_user.available = True
    db.commit()
    db.refresh(assign)
    return assign