from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from database import get_db
from models.models import (
    User, CandidateProfile, Education, Qualification,
    ProfessionalCertificate, Referee
)
from schemas import (
    ProfileUpdate, ProfileOut, EducationUpdate, EducationOut,
    QualificationUpdate, QualificationOut, CertificateCreate,
    CertificateOut, RefereeUpdate, RefereeOut
)
from auth import get_current_user
from typing import List

router = APIRouter(tags=["Profile"])


def _calc_completeness(profile, education, qualification, referees) -> float:
    score = 0
    total = 17
    fields = [
        profile.surname, profile.first_name, profile.gender,
        profile.date_of_birth, profile.place_of_birth, profile.national_id,
        profile.sub_county, profile.parish, profile.phone_number,
    ]
    score += sum(1 for f in fields if f)
    if education and education.school_attended:
        score += 1
    if qualification and qualification.level:
        score += 1
    if qualification and qualification.transcript_url:
        score += 1
    if qualification and qualification.certificate_url:
        score += 1
    if referees and len(referees) >= 1 and referees[0].full_name:
        score += 1
    if referees and len(referees) >= 1 and referees[0].phone_number:
        score += 1
    if referees and len(referees) >= 2 and referees[1].full_name:
        score += 1
    return round((score / total) * 100, 1)


@router.get("/me", response_model=ProfileOut)
async def get_my_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")
    return profile


@router.patch("/me", response_model=ProfileOut)
async def update_profile(
    body: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    result = await db.execute(
        select(CandidateProfile).where(CandidateProfile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(profile, field, value)

    # Recalculate completeness
    edu_r = await db.execute(select(Education).where(Education.profile_id == profile.id))
    edu = edu_r.scalar_one_or_none()
    qual_r = await db.execute(select(Qualification).where(Qualification.profile_id == profile.id))
    qual = qual_r.scalar_one_or_none()
    ref_r = await db.execute(select(Referee).where(Referee.profile_id == profile.id).order_by(Referee.order))
    refs = ref_r.scalars().all()
    profile.completeness = _calc_completeness(profile, edu, qual, refs)

    db.add(profile)
    await db.commit()
    await db.refresh(profile)
    return profile


@router.put("/me/education", response_model=EducationOut)
async def upsert_education(
    body: EducationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    edu_r = await db.execute(select(Education).where(Education.profile_id == profile.id))
    education = edu_r.scalar_one_or_none()

    if not education:
        education = Education(profile_id=profile.id)

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(education, field, value)

    db.add(education)
    await db.commit()
    await db.refresh(education)
    return education


@router.put("/me/qualification", response_model=QualificationOut)
async def upsert_qualification(
    body: QualificationUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()
    if not profile:
        raise HTTPException(status_code=404, detail="Profile not found")

    qual_r = await db.execute(select(Qualification).where(Qualification.profile_id == profile.id))
    qualification = qual_r.scalar_one_or_none()

    if not qualification:
        qualification = Qualification(profile_id=profile.id)

    for field, value in body.model_dump(exclude_none=True).items():
        setattr(qualification, field, value)

    db.add(qualification)
    await db.commit()
    await db.refresh(qualification)
    return qualification


@router.get("/me/certificates", response_model=List[CertificateOut])
async def get_certificates(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()
    result = await db.execute(
        select(ProfessionalCertificate).where(ProfessionalCertificate.profile_id == profile.id)
    )
    return result.scalars().all()


@router.post("/me/certificates", response_model=CertificateOut, status_code=201)
async def add_certificate(
    body: CertificateCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()
    cert = ProfessionalCertificate(profile_id=profile.id, **body.model_dump())
    db.add(cert)
    await db.commit()
    await db.refresh(cert)
    return cert


@router.delete("/me/certificates/{cert_id}", status_code=204)
async def delete_certificate(
    cert_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()
    result = await db.execute(
        select(ProfessionalCertificate).where(
            ProfessionalCertificate.id == cert_id,
            ProfessionalCertificate.profile_id == profile.id
        )
    )
    cert = result.scalar_one_or_none()
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found")
    await db.delete(cert)
    await db.commit()


@router.put("/me/referees", response_model=List[RefereeOut])
async def upsert_referees(
    body: List[RefereeUpdate],
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    prof_r = await db.execute(select(CandidateProfile).where(CandidateProfile.user_id == current_user.id))
    profile = prof_r.scalar_one_or_none()

    # Delete existing and recreate
    existing = await db.execute(select(Referee).where(Referee.profile_id == profile.id))
    for ref in existing.scalars().all():
        await db.delete(ref)

    new_refs = []
    for i, ref_data in enumerate(body[:2]):  # max 2 referees
        ref = Referee(profile_id=profile.id, order=i+1, **ref_data.model_dump(exclude={"order"}))
        db.add(ref)
        new_refs.append(ref)

    await db.commit()
    for ref in new_refs:
        await db.refresh(ref)
    return new_refs
