from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from typing import List, Optional
from database import get_db
from models.models import (
    User, Application, Vacancy, CandidateProfile,
    ApplicationStatus, UserRole, VacancyStatus
)
from schemas import ApplicationCreate, ApplicationOut, ApplicationDetailOut
from auth import get_current_user, require_role

router = APIRouter(tags=["Applications"])


def _build_app_out(app: Application) -> ApplicationOut:
    return ApplicationOut(
        id=app.id,
        vacancy_id=app.vacancy_id,
        vacancy_title=app.vacancy.title if app.vacancy else "",
        vacancy_department=app.vacancy.department if app.vacancy else "",
        status=app.status,
        cover_note=app.cover_note,
        submitted_at=app.submitted_at,
    )


@router.post("/", response_model=ApplicationOut, status_code=201)
async def apply(
    body: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    if current_user.role != UserRole.candidate:
        raise HTTPException(status_code=403, detail="Only candidates can apply")

    # Check vacancy exists and is open
    vac_r = await db.execute(select(Vacancy).where(Vacancy.id == body.vacancy_id))
    vacancy = vac_r.scalar_one_or_none()
    if not vacancy or vacancy.status != VacancyStatus.open:
        raise HTTPException(status_code=400, detail="Vacancy is not open for applications")

    # Check not already applied
    existing = await db.execute(
        select(Application).where(
            Application.candidate_id == current_user.id,
            Application.vacancy_id == body.vacancy_id
        )
    )
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="You have already applied for this vacancy")

    app = Application(
        candidate_id=current_user.id,
        vacancy_id=body.vacancy_id,
        cover_note=body.cover_note,
    )
    db.add(app)
    await db.commit()
    await db.refresh(app)

    # Load vacancy for response
    vac_r2 = await db.execute(select(Vacancy).where(Vacancy.id == app.vacancy_id))
    app.vacancy = vac_r2.scalar_one()
    return _build_app_out(app)


@router.get("/mine", response_model=List[ApplicationOut])
async def my_applications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Application)
        .where(Application.candidate_id == current_user.id)
        .order_by(Application.submitted_at.desc())
    )
    apps = result.scalars().all()
    out = []
    for app in apps:
        vac_r = await db.execute(select(Vacancy).where(Vacancy.id == app.vacancy_id))
        app.vacancy = vac_r.scalar_one_or_none()
        out.append(_build_app_out(app))
    return out


@router.get("/vacancy/{vacancy_id}", response_model=List[ApplicationDetailOut])
async def applications_for_vacancy(
    vacancy_id: int,
    status: Optional[ApplicationStatus] = None,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    query = select(Application).where(Application.vacancy_id == vacancy_id)
    if status:
        query = query.where(Application.status == status)
    query = query.order_by(Application.submitted_at.desc())
    result = await db.execute(query)
    apps = result.scalars().all()

    out = []
    for app in apps:
        vac_r = await db.execute(select(Vacancy).where(Vacancy.id == app.vacancy_id))
        app.vacancy = vac_r.scalar_one_or_none()
        user_r = await db.execute(select(User).where(User.id == app.candidate_id))
        candidate = user_r.scalar_one()
        prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == app.candidate_id))
        profile = prof_r.scalar_one_or_none()
        name = f"{profile.first_name or ''} {profile.surname or ''}".strip() if profile else candidate.email
        out.append(ApplicationDetailOut(
            id=app.id,
            vacancy_id=app.vacancy_id,
            vacancy_title=app.vacancy.title if app.vacancy else "",
            vacancy_department=app.vacancy.department if app.vacancy else "",
            status=app.status,
            cover_note=app.cover_note,
            submitted_at=app.submitted_at,
            candidate_email=candidate.email,
            candidate_name=name,
        ))
    return out


@router.patch("/{application_id}/status")
async def update_status(
    application_id: int,
    new_status: ApplicationStatus,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Application).where(Application.id == application_id))
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    app.status = new_status
    db.add(app)
    await db.commit()
    return {"status": "updated", "new_status": new_status}


@router.patch("/{application_id}/withdraw")
async def withdraw(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(Application).where(
            Application.id == application_id,
            Application.candidate_id == current_user.id
        )
    )
    app = result.scalar_one_or_none()
    if not app:
        raise HTTPException(status_code=404, detail="Application not found")
    if app.status not in [ApplicationStatus.submitted, ApplicationStatus.under_review]:
        raise HTTPException(status_code=400, detail="Cannot withdraw at this stage")
    app.status = ApplicationStatus.withdrawn
    db.add(app)
    await db.commit()
    return {"status": "withdrawn"}
