from pydantic import BaseModel, EmailStr
from datetime import datetime, date
from typing import Optional, List
from models.models import (
    UserRole, Gender, MaritalStatus, QualificationLevel,
    VacancyStatus, ApplicationStatus, InterviewStatus, OfferStatus
)


# ── Auth ──────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: EmailStr
    password: str
    is_internal: bool = False

class LoginRequest(BaseModel):
    email: EmailStr
    password: str

class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: UserRole
    email: str


# ── Profile ───────────────────────────────────────────────
class ProfileUpdate(BaseModel):
    surname: Optional[str] = None
    first_name: Optional[str] = None
    other_name: Optional[str] = None
    gender: Optional[Gender] = None
    date_of_birth: Optional[date] = None
    place_of_birth: Optional[str] = None
    nationality: Optional[str] = None
    national_id: Optional[str] = None
    passport_number: Optional[str] = None
    marital_status: Optional[MaritalStatus] = None
    sub_county: Optional[str] = None
    parish: Optional[str] = None
    phone_number: Optional[str] = None
    is_caa_employee: Optional[bool] = None

class ProfileOut(BaseModel):
    id: int
    user_id: int
    surname: Optional[str]
    first_name: Optional[str]
    other_name: Optional[str]
    gender: Optional[Gender]
    date_of_birth: Optional[date]
    place_of_birth: Optional[str]
    nationality: Optional[str]
    national_id: Optional[str]
    passport_number: Optional[str]
    marital_status: Optional[MaritalStatus]
    sub_county: Optional[str]
    parish: Optional[str]
    phone_number: Optional[str]
    is_caa_employee: bool
    completeness: float
    model_config = {"from_attributes": True}


# ── Education ─────────────────────────────────────────────
class EducationUpdate(BaseModel):
    school_attended: Optional[str] = None
    olevel_english: Optional[str] = None
    olevel_math: Optional[str] = None
    olevel_physics: Optional[str] = None
    olevel_chemistry: Optional[str] = None
    olevel_biology: Optional[str] = None
    olevel_certificate_url: Optional[str] = None
    alevel_math: Optional[str] = None
    alevel_physics: Optional[str] = None
    alevel_economics: Optional[str] = None
    alevel_certificate_url: Optional[str] = None

class EducationOut(EducationUpdate):
    id: int
    profile_id: int
    model_config = {"from_attributes": True}


# ── Qualification ─────────────────────────────────────────
class QualificationUpdate(BaseModel):
    level: Optional[QualificationLevel] = None
    award_title: Optional[str] = None
    institution: Optional[str] = None
    year_completed: Optional[int] = None
    transcript_url: Optional[str] = None
    certificate_url: Optional[str] = None

class QualificationOut(QualificationUpdate):
    id: int
    profile_id: int
    model_config = {"from_attributes": True}


# ── Certificates ──────────────────────────────────────────
class CertificateCreate(BaseModel):
    name: Optional[str] = None
    file_url: Optional[str] = None
    is_required: bool = True

class CertificateOut(CertificateCreate):
    id: int
    profile_id: int
    model_config = {"from_attributes": True}


# ── Referees ──────────────────────────────────────────────
class RefereeUpdate(BaseModel):
    full_name: Optional[str] = None
    job_title: Optional[str] = None
    phone_number: Optional[str] = None
    email: Optional[str] = None
    order: int = 1

class RefereeOut(RefereeUpdate):
    id: int
    profile_id: int
    model_config = {"from_attributes": True}


# ── Vacancies ─────────────────────────────────────────────
class VacancyCreate(BaseModel):
    title: str
    department: str
    location: str = "Kampala, Uganda"
    description: str
    requirements: str
    min_qualification: Optional[QualificationLevel] = None
    vacancies_count: int = 1
    is_internal: bool = False
    deadline: Optional[date] = None

class VacancyUpdate(BaseModel):
    title: Optional[str] = None
    department: Optional[str] = None
    location: Optional[str] = None
    description: Optional[str] = None
    requirements: Optional[str] = None
    min_qualification: Optional[QualificationLevel] = None
    vacancies_count: Optional[int] = None
    is_internal: Optional[bool] = None
    status: Optional[VacancyStatus] = None
    deadline: Optional[date] = None

class VacancyOut(BaseModel):
    id: int
    title: str
    department: str
    location: str
    description: str
    requirements: str
    min_qualification: Optional[QualificationLevel]
    vacancies_count: int
    is_internal: bool
    status: VacancyStatus
    deadline: Optional[date]
    created_at: datetime
    application_count: int = 0
    model_config = {"from_attributes": True}


# ── Applications ──────────────────────────────────────────
class ApplicationCreate(BaseModel):
    vacancy_id: int
    cover_note: Optional[str] = None

class ApplicationOut(BaseModel):
    id: int
    vacancy_id: int
    vacancy_title: str
    vacancy_department: str
    status: ApplicationStatus
    cover_note: Optional[str]
    submitted_at: datetime
    model_config = {"from_attributes": True}

class ApplicationDetailOut(ApplicationOut):
    candidate_email: str
    candidate_name: str
    model_config = {"from_attributes": True}


# ── Shortlist ─────────────────────────────────────────────
class ShortlistCreate(BaseModel):
    application_id: int
    notes: Optional[str] = None
    score: Optional[float] = None

class ShortlistOut(BaseModel):
    id: int
    application_id: int
    notes: Optional[str]
    score: Optional[float]
    shortlisted_at: datetime
    model_config = {"from_attributes": True}


# ── Interviews ────────────────────────────────────────────
class InterviewCreate(BaseModel):
    application_id: int
    scheduled_at: datetime
    location: Optional[str] = None
    notes: Optional[str] = None

class InterviewUpdate(BaseModel):
    scheduled_at: Optional[datetime] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    feedback: Optional[str] = None
    score: Optional[float] = None
    status: Optional[InterviewStatus] = None

class InterviewOut(BaseModel):
    id: int
    application_id: int
    scheduled_at: datetime
    location: Optional[str]
    notes: Optional[str]
    feedback: Optional[str]
    score: Optional[float]
    status: InterviewStatus
    model_config = {"from_attributes": True}


# ── Offers ────────────────────────────────────────────────
class OfferCreate(BaseModel):
    application_id: int
    offer_letter_url: Optional[str] = None
    salary: Optional[str] = None
    start_date: Optional[date] = None
    expiry_date: Optional[date] = None

class OfferRespond(BaseModel):
    status: OfferStatus  # accepted or declined
    candidate_response_note: Optional[str] = None

class OfferOut(BaseModel):
    id: int
    application_id: int
    offer_letter_url: Optional[str]
    salary: Optional[str]
    start_date: Optional[date]
    expiry_date: Optional[date]
    status: OfferStatus
    candidate_response_note: Optional[str]
    created_at: datetime
    model_config = {"from_attributes": True}


# ── Dashboard ─────────────────────────────────────────────
class CandidateDashboard(BaseModel):
    applications_submitted: int
    shortlisted: int
    interviews_scheduled: int
    offers_received: int
    profile_completeness: float
    recent_applications: List[ApplicationOut]

class AdminDashboard(BaseModel):
    total_vacancies: int
    open_vacancies: int
    total_applications: int
    shortlisted: int
    interviews_scheduled: int
    offers_made: int

# ── Media ─────────────────────────────────────────────────
class UploadSignature(BaseModel):
    signature: str
    timestamp: int
    api_key: str
    cloud_name: str
