"""
Routes for NGO operations.

NGOs can search for available food by location, create requests for specific
food items, view their existing requests, list available volunteers and
assign them to accepted requests.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, security

router = APIRouter(prefix="/ngo", tags=["ngo"])


@router.get("/foods", response_model=list[schemas.FoodOut])
def search_foods(
    state: str | None = None,
    district: str | None = None,
    db: Session = Depends(security.get_db),
) -> list[schemas.FoodOut]:
    """
    Retrieve available foods filtered by optional state and district.
    """

    query = db.query(models.Food).filter(models.Food.available.is_(True))
    if state:
        query = query.filter(models.Food.state == state)
    if district:
        query = query.filter(models.Food.district == district)
    return query.all()


@router.post("/requests", response_model=schemas.RequestOut)
def create_request(
    req_data: schemas.RequestCreate,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.RequestOut:
    """
    Submit a request for a food item. Only NGOs can request food.
    """

    if current_user.role != models.Role.ngo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGOs can request food")
    food = db.query(models.Food).filter(models.Food.id == req_data.food_id, models.Food.available.is_(True)).first()
    if not food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not available")
    existing = db.query(models.Request).filter(
        models.Request.food_id == req_data.food_id,
        models.Request.ngo_id == current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="You have already requested this food")
    req = models.Request(
        food_id=req_data.food_id,
        ngo_id=current_user.id,
        status=models.RequestStatus.requested,
    )
    db.add(req)
    db.commit()
    db.refresh(req)
    return req


@router.get("/requests", response_model=list[schemas.RequestOut])
def list_my_requests(
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> list[schemas.RequestOut]:
    """List all requests made by the current NGO."""

    if current_user.role != models.Role.ngo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGOs can view their requests")
    return db.query(models.Request).filter(models.Request.ngo_id == current_user.id).all()


@router.post("/requests/{request_id}/assign", response_model=schemas.VolunteerAssignmentOut)
def assign_volunteer(
    request_id: int,
    assignment: schemas.VolunteerAssignmentCreate,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.VolunteerAssignmentOut:
    """
    Assign a volunteer to an accepted request.

    The selected volunteer must be available and located in the same
    state/district as the food. After assignment the volunteer's
    availability is set to ``False`` to prevent double booking.
    """

    if current_user.role != models.Role.ngo:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only NGOs can assign volunteers")
    req = db.query(models.Request).filter(
        models.Request.id == request_id,
        models.Request.ngo_id == current_user.id,
        models.Request.status == models.RequestStatus.accepted,
    ).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request not found or not accepted")
    # ensure the chosen volunteer is available and in the same location
    volunteer = db.query(models.User).filter(
        models.User.id == assignment.volunteer_id,
        models.User.role == models.Role.volunteer,
        models.User.available.is_(True),
        models.User.state == req.food.state,
        models.User.district == req.food.district,
    ).first()
    if not volunteer:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Volunteer not available in this location")
    # create assignment
    assign = models.VolunteerAssignment(
        request_id=req.id,
        volunteer_id=volunteer.id,
        status=models.VolunteerAssignmentStatus.assigned,
    )
    # link assignment and update volunteer availability
    req.assignment = assign
    volunteer.available = False
    db.add(assign)
    db.commit()
    db.refresh(assign)
    return assign


@router.get("/volunteers", response_model=list[schemas.UserOut])
def list_available_volunteers(
    state: str | None = None,
    district: str | None = None,
    db: Session = Depends(security.get_db),
) -> list[schemas.UserOut]:
    """
    List volunteers who are currently available. NGOs can filter by location.
    """

    query = db.query(models.User).filter(
        models.User.role == models.Role.volunteer,
        models.User.available.is_(True),
    )
    if state:
        query = query.filter(models.User.state == state)
    if district:
        query = query.filter(models.User.district == district)
    return query.all()