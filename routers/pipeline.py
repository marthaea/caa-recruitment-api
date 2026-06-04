from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List
from database import get_db
from models.models import (
    User, Application, ShortlistEntry, Interview,
    Offer, ApplicationStatus, OfferStatus, UserRole
)
from schemas import (
    ShortlistCreate, ShortlistOut,
    InterviewCreate, InterviewUpdate, InterviewOut,
    OfferCreate, OfferRespond, OfferOut
)
from auth import get_current_user, require_role

router = APIRouter(tags=["Pipeline"])


# ── Shortlisting ──────────────────────────────────────────
@router.post("/shortlist", response_model=ShortlistOut, status_code=201)
async def shortlist_candidate(
    body: ShortlistCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    app_r = await db.execute(select(Application).where(Application.id == body.application_id))
    app = app_r.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    existing = await db.execute(
        select(ShortlistEntry).where(ShortlistEntry.application_id == body.application_id)
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Already shortlisted")

    entry = ShortlistEntry(
        application_id=body.application_id,
        shortlisted_by=current_user.id,
        notes=body.notes,
        score=body.score,
    )
    db.add(entry)
    app.status = ApplicationStatus.shortlisted
    db.add(app)
    await db.commit()
    await db.refresh(entry)
    return entry


@router.delete("/shortlist/{application_id}", status_code=204)
async def remove_from_shortlist(
    application_id: int,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(ShortlistEntry).where(ShortlistEntry.application_id == application_id)
    )
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail="Not shortlisted")
    await db.delete(entry)

    app_r = await db.execute(select(Application).where(Application.id == application_id))
    app = app_r.scalar_one_or_none()
    if app:
        app.status = ApplicationStatus.under_review
        db.add(app)
    await db.commit()


# ── Interviews ────────────────────────────────────────────
@router.post("/interviews", response_model=InterviewOut, status_code=201)
async def schedule_interview(
    body: InterviewCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    app_r = await db.execute(select(Application).where(Application.id == body.application_id))
    app = app_r.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    interview = Interview(
        application_id=body.application_id,
        scheduled_by=current_user.id,
        scheduled_at=body.scheduled_at,
        location=body.location,
        notes=body.notes,
    )
    db.add(interview)
    app.status = ApplicationStatus.interview_scheduled
    db.add(app)
    await db.commit()
    await db.refresh(interview)
    return interview


@router.patch("/interviews/{interview_id}", response_model=InterviewOut)
async def update_interview(
    interview_id: int,
    body: InterviewUpdate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Interview).where(Interview.id == interview_id))
    interview = result.scalar_one_or_none()
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(interview, field, value)

    # If completed, update application status
    if body.status and body.status.value == "completed":
        app_r = await db.execute(select(Application).where(Application.id == interview.application_id))
        app = app_r.scalar_one_or_none()
        if app:
            app.status = ApplicationStatus.interviewed
            db.add(app)

    db.add(interview)
    await db.commit()
    await db.refresh(interview)
    return interview


@router.get("/interviews/application/{application_id}", response_model=List[InterviewOut])
async def get_interviews(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Interview)
        .where(Interview.application_id == application_id)
        .order_by(Interview.scheduled_at)
    )
    return result.scalars().all()


# ── Offers ────────────────────────────────────────────────
@router.post("/offers", response_model=OfferOut, status_code=201)
async def make_offer(
    body: OfferCreate,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db)
):
    app_r = await db.execute(select(Application).where(Application.id == body.application_id))
    app = app_r.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")

    existing = await db.execute(select(Offer).where(Offer.application_id == body.application_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="Offer already made")

    offer = Offer(issued_by=current_user.id, **body.model_dump())
    db.add(offer)
    app.status = ApplicationStatus.offered
    db.add(app)
    await db.commit()
    await db.refresh(offer)
    return offer


@router.patch("/offers/{offer_id}/respond", response_model=OfferOut)
async def respond_to_offer(
    offer_id: int,
    body: OfferRespond,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Offer).where(Offer.id == offer_id))
    offer = result.scalar_one_or_none()
    if not offer:
        raise HTTPException(status_code=404, detail="Offer not found")

    # Verify candidate owns this application
    app_r = await db.execute(select(Application).where(Application.id == offer.application_id))
    app = app_r.scalar_one_or_none()
    if app.candidate_id != current_user.id:
        raise HTTPException(status_code=403, detail="Not your offer")

    offer.status = body.status
    offer.candidate_response_note = body.candidate_response_note
    db.add(offer)
    await db.commit()
    await db.refresh(offer)
    return offer


@router.get("/offers/mine", response_model=List[OfferOut])
async def my_offers(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    apps_r = await db.execute(
        select(Application).where(Application.candidate_id == current_user.id)
    )
    app_ids = [a.id for a in apps_r.scalars().all()]
    if not app_ids:
        return []
    result = await db.execute(select(Offer).where(Offer.application_id.in_(app_ids)))
    return result.scalars().all()
