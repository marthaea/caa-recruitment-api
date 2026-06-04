from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from database import get_db
from models.models import (
    User, Application, Vacancy, ShortlistEntry, Interview,
    Offer, CandidateProfile, ApplicationStatus, VacancyStatus,
    InterviewStatus, UserRole
)
from schemas import CandidateDashboard, AdminDashboard, ApplicationOut
from auth import get_current_user

router = APIRouter(tags=["Dashboard"])


@router.get("/candidate", response_model=CandidateDashboard)
async def candidate_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # All my applications
    apps_r = await db.execute(
        select(Application)
        .where(Application.candidate_id == current_user.id)
        .order_by(Application.submitted_at.desc())
    )
    all_apps = apps_r.scalars().all()

    shortlisted = sum(1 for a in all_apps if a.status == ApplicationStatus.shortlisted)
    interviews = sum(1 for a in all_apps if a.status == ApplicationStatus.interview_scheduled)
    offers = sum(1 for a in all_apps if a.status == ApplicationStatus.offered)

    prof_r = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = prof_r.scalar_one_or_none()
    completeness = profile.completeness if profile else 0.0

    # Recent 5 applications with vacancy info
    recent = []
    for app in all_apps[:5]:
        vac_r = await db.execute(select(Vacancy).where(Vacancy.id == app.vacancy_id))
        app.vacancy = vac_r.scalar_one_or_none()
        recent.append(ApplicationOut(
            id=app.id,
            vacancy_id=app.vacancy_id,
            vacancy_title=app.vacancy.title if app.vacancy else "",
            vacancy_department=app.vacancy.department if app.vacancy else "",
            status=app.status,
            cover_note=app.cover_note,
            submitted_at=app.submitted_at,
        ))

    return CandidateDashboard(
        applications_submitted=len(all_apps),
        shortlisted=shortlisted,
        interviews_scheduled=interviews,
        offers_received=offers,
        profile_completeness=completeness,
        recent_applications=recent,
    )


@router.get("/admin", response_model=AdminDashboard)
async def admin_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    total_vac = await db.execute(select(func.count()).select_from(Vacancy))
    open_vac = await db.execute(select(func.count()).where(Vacancy.status == VacancyStatus.open))
    total_apps = await db.execute(select(func.count()).select_from(Application))
    shortlisted = await db.execute(
        select(func.count()).where(Application.status == ApplicationStatus.shortlisted)
    )
    interviews = await db.execute(
        select(func.count()).where(Application.status == ApplicationStatus.interview_scheduled)
    )
    offers = await db.execute(
        select(func.count()).where(Application.status == ApplicationStatus.offered)
    )

    return AdminDashboard(
        total_vacancies=total_vac.scalar(),
        open_vacancies=open_vac.scalar(),
        total_applications=total_apps.scalar(),
        shortlisted=shortlisted.scalar(),
        interviews_scheduled=interviews.scalar(),
        offers_made=offers.scalar(),
    )
