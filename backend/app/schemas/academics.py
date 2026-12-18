from datetime import date

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class StrictModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class ProgramCreate(StrictModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)


class ProgramOut(StrictModel):
    id: int
    code: str
    name: str
    is_active: bool


class SubjectCreate(StrictModel):
    code: str = Field(min_length=1, max_length=50)
    name: str = Field(min_length=1, max_length=200)
    semester: str = Field(min_length=1, max_length=50)
    academic_year: str = Field(min_length=1, max_length=50)


class SubjectOut(StrictModel):
    id: int
    code: str
    name: str
    semester: str
    academic_year: str
    is_active: bool


class UserCreate(StrictModel):
    email: EmailStr
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=12, max_length=256)
    role: str = Field(pattern="^(admin|teacher|student)$")
    roll_no: str | None = None
    employee_code: str | None = None


class UserOut(StrictModel):
    id: int
    email: EmailStr
    full_name: str
    role: str
    is_active: bool


class CourseOfferingCreate(StrictModel):
    subject_id: int
    teacher_id: int
    program_id: int | None = None
    batch: str | None = None
    section: str | None = None
    academic_year: str
    semester: str


class CourseOfferingOut(StrictModel):
    id: int
    subject_id: int
    teacher_id: int
    subject_code: str
    subject_name: str
    academic_year: str
    semester: str
    section: str | None


class EnrollmentCreate(StrictModel):
    student_id: int
    course_offering_id: int


class CourseOutcomeCreate(StrictModel):
    course_offering_id: int
    code: str = Field(min_length=1, max_length=50)
    description: str | None = None


class ProgramOutcomeCreate(StrictModel):
    program_id: int
    code: str = Field(min_length=1, max_length=50)
    type: str = Field(pattern="^(po|pso)$")
    description: str | None = None


class CoPoMappingItem(StrictModel):
    co_id: int
    po_id: int
    level: int = Field(ge=0, le=3)


class CoPoMapBulkUpsert(StrictModel):
    course_offering_id: int
    mappings: list[CoPoMappingItem]


class AttainmentConfigCreate(StrictModel):
    course_offering_id: int | None = None
    formative_weight_pct: float = Field(default=50, ge=0, le=100)
    summative_weight_pct: float = Field(default=50, ge=0, le=100)
    direct_weight_pct: float = Field(default=90, ge=0, le=100)
    indirect_weight_pct: float = Field(default=10, ge=0, le=100)
    target_pct: float = Field(default=60, ge=0, le=100)
    level_1_min_pct: float = Field(default=50, ge=0, le=100)
    level_2_min_pct: float = Field(default=60, ge=0, le=100)
    level_3_min_pct: float = Field(default=70, ge=0, le=100)
    ces_weighted_mode: bool = False
