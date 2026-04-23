"""
Routes for donor-specific operations.

Donors can create, update, delete, and toggle availability of their food
listings. They can also manage incoming requests from NGOs by accepting or
rejecting them and can mark food as handed over once it has been collected.
"""

from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from .. import models, schemas, security

router = APIRouter(prefix="/donor", tags=["donor"])


@router.post("/foods", response_model=schemas.FoodOut)
def create_food(
    food: schemas.FoodCreate,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.FoodOut:
    """
    Create a new food listing.

    Only users with role ``donor`` can create food items. The food inherits
    the donor's location so that NGOs can filter by state and district.
    """

    if current_user.role != models.Role.donor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only donors can post food")
    db_food = models.Food(
        donor_id=current_user.id,
        description=food.description,
        quantity=food.quantity,
        expiry_date=food.expiry_date,
        state=current_user.state,
        district=current_user.district,
        available=True,
    )
    db.add(db_food)
    db.commit()
    db.refresh(db_food)
    return db_food


@router.get("/foods", response_model=list[schemas.FoodOut])
def list_foods(
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> list[schemas.FoodOut]:
    """List all foods posted by the current donor."""

    if current_user.role != models.Role.donor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only donors can view their food items")
    foods = db.query(models.Food).filter(models.Food.donor_id == current_user.id).all()
    return foods


@router.put("/foods/{food_id}", response_model=schemas.FoodOut)
def update_food(
    food_id: int,
    food: schemas.FoodCreate,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.FoodOut:
    """
    Update an existing food listing.
    """

    db_food = (
        db.query(models.Food)
        .filter(models.Food.id == food_id, models.Food.donor_id == current_user.id)
        .first()
    )
    if not db_food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")
    db_food.description = food.description
    db_food.quantity = food.quantity
    db_food.expiry_date = food.expiry_date
    db.commit()
    db.refresh(db_food)
    return db_food


@router.delete("/foods/{food_id}")
def delete_food(
    food_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> dict:
    """Delete a food listing."""

    db_food = (
        db.query(models.Food)
        .filter(models.Food.id == food_id, models.Food.donor_id == current_user.id)
        .first()
    )
    if not db_food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")
    db.delete(db_food)
    db.commit()
    return {"message": "Food deleted"}


@router.post("/foods/{food_id}/toggle")
def toggle_food_availability(
    food_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> dict:
    """Toggle a food listing's availability."""

    db_food = (
        db.query(models.Food)
        .filter(models.Food.id == food_id, models.Food.donor_id == current_user.id)
        .first()
    )
    if not db_food:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Food not found")
    db_food.available = not db_food.available
    db.commit()
    return {"available": db_food.available}


@router.get("/requests", response_model=list[schemas.RequestOut])
def list_requests(
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> list[schemas.RequestOut]:
    """
    Retrieve all requests associated with the donor's food items.

    This view joins the ``requests`` and ``foods`` tables to ensure that
    donors only see requests for their own food listings.
    """

    if current_user.role != models.Role.donor:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only donors can view requests")
    requests = (
        db.query(models.Request)
        .join(models.Food)
        .filter(models.Food.donor_id == current_user.id)
        .all()
    )
    return requests


@router.post("/requests/{request_id}/accept", response_model=schemas.RequestOut)
def accept_request(
    request_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.RequestOut:
    """
    Accept an NGO's request for a food item.

    Marks the request as ``accepted`` and sets the food's availability
    to ``False`` so it is no longer visible to other NGOs.
    """

    req = db.query(models.Request).filter(models.Request.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if req.food.donor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised")
    req.status = models.RequestStatus.accepted
    req.updated_at = datetime.utcnow()
    req.food.available = False
    db.commit()
    db.refresh(req)
    return req


@router.post("/requests/{request_id}/reject", response_model=schemas.RequestOut)
def reject_request(
    request_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.RequestOut:
    """
    Reject an NGO's request for a food item.
    """

    req = db.query(models.Request).filter(models.Request.id == request_id).first()
    if not req:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Request not found")
    if req.food.donor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised")
    req.status = models.RequestStatus.rejected
    req.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(req)
    return req


@router.post("/requests/{request_id}/handover", response_model=schemas.RequestOut)
def handover_food(
    request_id: int,
    current_user: models.User = Depends(security.get_current_active_user),
    db: Session = Depends(security.get_db),
) -> schemas.RequestOut:
    """
    Mark a request as collected by the volunteer.

    When the donor hands the food to the assigned volunteer, they call this
    endpoint to update the assignment and request status. It also records
    timestamps on the assignment for future reporting.
    """

    req = db.query(models.Request).filter(models.Request.id == request_id).first()
    if not req or req.status != models.RequestStatus.accepted:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Request not accepted or not found")
    if req.food.donor_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not authorised")
    if req.assignment:
        req.assignment.status = models.VolunteerAssignmentStatus.collected
        req.assignment.collected_at = datetime.utcnow()
    req.status = models.RequestStatus.collected
    req.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(req)
    return req