from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from typing import List, Optional
from database import get_db
from models.models import User, Vacancy, Application, VacancyStatus, UserRole
from schemas import VacancyCreate, VacancyUpdate, VacancyOut
from auth import get_current_user, require_role

router = APIRouter(tags=["Vacancies"])


@router.get("/", response_model=List[VacancyOut])
async def list_vacancies(
    status: Optional[VacancyStatus] = VacancyStatus.open,
    department: Optional[str] = None,
    search: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    query = select(Vacancy)
    if status:
        query = query.where(Vacancy.status == status)
    if department:
        query = query.where(Vacancy.department == department)
    if search:
        query = query.where(Vacancy.title.ilike(f"%{search}%"))
    # Candidates only see external vacancies (unless CAA employee)
    if current_user.role == UserRole.candidate and not current_user.is_internal:
        query = query.where(Vacancy.is_internal == False)  # noqa
    query = query.order_by(Vacancy.created_at.desc())
    result = await db.execute(query)
    vacancies = result.scalars().all()

    out = []
    for v in vacancies:
        count_r = await db.execute(
            select(func.count()).where(Application.vacancy_id == v.id)
        )
        count = count_r.scalar()
        out.append(VacancyOut(
            id=v.id, title=v.title, department=v.department,
            location=v.location, description=v.description,
            requirements=v.requirements, min_qualification=v.min_qualification,
            vacancies_count=v.vacancies_count, is_internal=v.is_internal,
            status=v.status, deadline=v.deadline, created_at=v.created_at,
            application_count=count,
        ))
    return out


@router.get("/{vacancy_id}", response_model=VacancyOut)
async def get_vacancy(
    vacancy_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    v = result.scalar_one_or_none()
    if not v:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    count_r = await db.execute(select(func.count()).where(Application.vacancy_id == v.id))
    count = count_r.scalar()
    return VacancyOut(
        id=v.id, title=v.title, department=v.department,
        location=v.location, description=v.description,
        requirements=v.requirements, min_qualification=v.min_qualification,
        vacancies_count=v.vacancies_count, is_internal=v.is_internal,
        status=v.status, deadline=v.deadline, created_at=v.created_at,
        application_count=count,
    )


@router.post("/", response_model=VacancyOut, status_code=201)
async def create_vacancy(
    body: VacancyCreate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    vacancy = Vacancy(created_by=current_user.id, **body.model_dump())
    db.add(vacancy)
    await db.commit()
    await db.refresh(vacancy)
    return VacancyOut(**{c.name: getattr(vacancy, c.name) for c in vacancy.__table__.columns}, application_count=0)


@router.patch("/{vacancy_id}", response_model=VacancyOut)
async def update_vacancy(
    vacancy_id: int,
    body: VacancyUpdate,
    current_user: User = Depends(require_role(UserRole.admin, UserRole.hiring_manager)),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    for field, value in body.model_dump(exclude_none=True).items():
        setattr(vacancy, field, value)
    db.add(vacancy)
    await db.commit()
    await db.refresh(vacancy)
    count_r = await db.execute(select(func.count()).where(Application.vacancy_id == vacancy.id))
    count = count_r.scalar()
    return VacancyOut(**{c.name: getattr(vacancy, c.name) for c in vacancy.__table__.columns}, application_count=count)


@router.delete("/{vacancy_id}", status_code=204)
async def delete_vacancy(
    vacancy_id: int,
    current_user: User = Depends(require_role(UserRole.admin)),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Vacancy).where(Vacancy.id == vacancy_id))
    vacancy = result.scalar_one_or_none()
    if not vacancy:
        raise HTTPException(status_code=404, detail="Vacancy not found")
    await db.delete(vacancy)
    await db.commit()
