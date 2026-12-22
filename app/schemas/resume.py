"""Pydantic schemas for resume upload and structured resume profile."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ExperienceItem(BaseModel):
    role: str = ""
    company: str = ""
    duration: str = ""
    highlights: list[str] = Field(default_factory=list)


class ProjectItem(BaseModel):
    name: str = ""
    description: str = ""
    technologies: list[str] = Field(default_factory=list)
    highlights: list[str] = Field(default_factory=list)


class EducationItem(BaseModel):
    degree: str = ""
    institution: str = ""
    year: str = ""


class StructuredResumeProfile(BaseModel):
    """Structured profile fields defined in FR-08."""

    summary: str = ""
    skills: list[str] = Field(default_factory=list)
    experience: list[ExperienceItem] = Field(default_factory=list)
    projects: list[ProjectItem] = Field(default_factory=list)
    education: list[EducationItem] = Field(default_factory=list)
    certifications: list[str] = Field(default_factory=list)
    achievements: list[str] = Field(default_factory=list)
    tools_and_technologies: list[str] = Field(default_factory=list)
    areas_to_verify: list[str] = Field(default_factory=list)


class ResumeProfileResponse(BaseModel):
    """API response containing extracted/edited resume profile."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    session_id: str
    original_filename: str
    structured_profile: StructuredResumeProfile
    text_char_count: int = 0
    created_at: datetime
    updated_at: datetime


class ResumeProfilePatchRequest(BaseModel):
    """Allow candidate to correct extracted profile fields (FR-09)."""

    summary: str | None = Field(default=None, max_length=2000)
    skills: list[str] | None = None
    experience: list[ExperienceItem] | None = None
    projects: list[ProjectItem] | None = None
    education: list[EducationItem] | None = None
    certifications: list[str] | None = None
    achievements: list[str] | None = None
    tools_and_technologies: list[str] | None = None
    areas_to_verify: list[str] | None = None
