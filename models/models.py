from sqlalchemy import (
    Column, Integer, String, Text, Boolean,
    ForeignKey, DateTime, Date, Enum, Float, func
)
from sqlalchemy.orm import relationship
import enum
from database import Base


class UserRole(str, enum.Enum):
    candidate = "candidate"
    admin = "admin"
    hiring_manager = "hiring_manager"

class Gender(str, enum.Enum):
    male = "male"
    female = "female"

class MaritalStatus(str, enum.Enum):
    single = "single"
    married = "married"
    divorced = "divorced"
    widowed = "widowed"

class QualificationLevel(str, enum.Enum):
    certificate = "certificate"
    diploma = "diploma"
    bachelors = "bachelors"
    postgraduate_diploma = "postgraduate_diploma"
    masters = "masters"
    phd = "phd"
    other = "other"

class VacancyStatus(str, enum.Enum):
    draft = "draft"
    open = "open"
    closed = "closed"
    cancelled = "cancelled"

class ApplicationStatus(str, enum.Enum):
    submitted = "submitted"
    under_review = "under_review"
    shortlisted = "shortlisted"
    interview_scheduled = "interview_scheduled"
    interviewed = "interviewed"
    offered = "offered"
    rejected = "rejected"
    withdrawn = "withdrawn"

class InterviewStatus(str, enum.Enum):
    scheduled = "scheduled"
    completed = "completed"
    cancelled = "cancelled"
    no_show = "no_show"

class OfferStatus(str, enum.Enum):
    pending = "pending"
    accepted = "accepted"
    declined = "declined"
    expired = "expired"


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(150), unique=True, nullable=False, index=True)
    password_hash = Column(Text, nullable=False)
    role = Column(Enum(UserRole), default=UserRole.candidate, nullable=False)
    is_active = Column(Boolean, default=True)
    is_internal = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    profile = relationship("CandidateProfile", back_populates="user", uselist=False)
    applications = relationship("Application", back_populates="candidate")


class CandidateProfile(Base):
    __tablename__ = "candidate_profiles"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True, nullable=False)
    surname = Column(String(100), nullable=True)
    first_name = Column(String(100), nullable=True)
    other_name = Column(String(100), nullable=True)
    gender = Column(Enum(Gender), nullable=True)
    date_of_birth = Column(Date, nullable=True)
    place_of_birth = Column(String(100), nullable=True)
    nationality = Column(String(100), default="Ugandan")
    national_id = Column(String(20), nullable=True)
    passport_number = Column(String(20), nullable=True)
    marital_status = Column(Enum(MaritalStatus), nullable=True)
    sub_county = Column(String(100), nullable=True)
    parish = Column(String(100), nullable=True)
    phone_number = Column(String(20), nullable=True)
    is_caa_employee = Column(Boolean, default=False)
    completeness = Column(Float, default=0.0)
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    user = relationship("User", back_populates="profile")
    education = relationship("Education", back_populates="profile", uselist=False)
    qualification = relationship("Qualification", back_populates="profile", uselist=False)
    certificates = relationship("ProfessionalCertificate", back_populates="profile")
    referees = relationship("Referee", back_populates="profile")


class Education(Base):
    __tablename__ = "education"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id"), unique=True)
    school_attended = Column(String(200), nullable=True)
    olevel_english = Column(String(5), nullable=True)
    olevel_math = Column(String(5), nullable=True)
    olevel_physics = Column(String(5), nullable=True)
    olevel_chemistry = Column(String(5), nullable=True)
    olevel_biology = Column(String(5), nullable=True)
    olevel_certificate_url = Column(Text, nullable=True)
    alevel_math = Column(String(5), nullable=True)
    alevel_physics = Column(String(5), nullable=True)
    alevel_economics = Column(String(5), nullable=True)
    alevel_certificate_url = Column(Text, nullable=True)
    profile = relationship("CandidateProfile", back_populates="education")


class Qualification(Base):
    __tablename__ = "qualifications"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id"), unique=True)
    level = Column(Enum(QualificationLevel), nullable=True)
    award_title = Column(String(200), nullable=True)
    institution = Column(String(200), nullable=True)
    year_completed = Column(Integer, nullable=True)
    transcript_url = Column(Text, nullable=True)
    certificate_url = Column(Text, nullable=True)
    profile = relationship("CandidateProfile", back_populates="qualification")


class ProfessionalCertificate(Base):
    __tablename__ = "professional_certificates"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id"))
    name = Column(String(200), nullable=True)
    file_url = Column(Text, nullable=True)
    is_required = Column(Boolean, default=True)
    profile = relationship("CandidateProfile", back_populates="certificates")


class Referee(Base):
    __tablename__ = "referees"
    id = Column(Integer, primary_key=True, index=True)
    profile_id = Column(Integer, ForeignKey("candidate_profiles.id"))
    full_name = Column(String(200), nullable=True)
    job_title = Column(String(200), nullable=True)
    phone_number = Column(String(20), nullable=True)
    email = Column(String(150), nullable=True)
    order = Column(Integer, default=1)
    profile = relationship("CandidateProfile", back_populates="referees")


class Vacancy(Base):
    __tablename__ = "vacancies"
    id = Column(Integer, primary_key=True, index=True)
    created_by = Column(Integer, ForeignKey("users.id"))
    title = Column(String(200), nullable=False)
    department = Column(String(200), nullable=False)
    location = Column(String(200), default="Kampala, Uganda")
    description = Column(Text, nullable=False)
    requirements = Column(Text, nullable=False)
    min_qualification = Column(Enum(QualificationLevel), nullable=True)
    vacancies_count = Column(Integer, default=1)
    is_internal = Column(Boolean, default=False)
    status = Column(Enum(VacancyStatus), default=VacancyStatus.open)
    deadline = Column(Date, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    applications = relationship("Application", back_populates="vacancy")


class Application(Base):
    __tablename__ = "applications"
    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    vacancy_id = Column(Integer, ForeignKey("vacancies.id"), nullable=False)
    status = Column(Enum(ApplicationStatus), default=ApplicationStatus.submitted)
    cover_note = Column(Text, nullable=True)
    submitted_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    candidate = relationship("User", back_populates="applications")
    vacancy = relationship("Vacancy", back_populates="applications")
    shortlist_entry = relationship("ShortlistEntry", back_populates="application", uselist=False)
    interviews = relationship("Interview", back_populates="application")
    offer = relationship("Offer", back_populates="application", uselist=False)


class ShortlistEntry(Base):
    __tablename__ = "shortlist"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), unique=True)
    shortlisted_by = Column(Integer, ForeignKey("users.id"))
    notes = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    shortlisted_at = Column(DateTime(timezone=True), server_default=func.now())
    application = relationship("Application", back_populates="shortlist_entry")


class Interview(Base):
    __tablename__ = "interviews"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"))
    scheduled_by = Column(Integer, ForeignKey("users.id"))
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    location = Column(String(300), nullable=True)
    notes = Column(Text, nullable=True)
    feedback = Column(Text, nullable=True)
    score = Column(Float, nullable=True)
    status = Column(Enum(InterviewStatus), default=InterviewStatus.scheduled)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    application = relationship("Application", back_populates="interviews")


class Offer(Base):
    __tablename__ = "offers"
    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id"), unique=True)
    issued_by = Column(Integer, ForeignKey("users.id"))
    offer_letter_url = Column(Text, nullable=True)
    salary = Column(String(100), nullable=True)
    start_date = Column(Date, nullable=True)
    expiry_date = Column(Date, nullable=True)
    status = Column(Enum(OfferStatus), default=OfferStatus.pending)
    candidate_response_note = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    application = relationship("Application", back_populates="offer")
