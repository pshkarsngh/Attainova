"""Idempotent local demo seed.

Creates two teachers, two students, one subject, two course offerings, COs, PO/PSOs,
CO-PO mapping, attainment configs, a published CIE-I exam, and an active OCR model stub.
"""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.session import SessionLocal
from app.models import (
    AttainmentConfig,
    CoPoMap,
    CourseOffering,
    CourseOutcome,
    Exam,
    ExamQuestion,
    OcrModelVersion,
    Program,
    ProgramOutcome,
    StudentEnrollment,
    StudentProfile,
    Subject,
    TeacherProfile,
    TemplateVersion,
    User,
)

DEMO_USERS = [
    {"email": "admin@college.edu", "full_name": "Demo Admin", "password": "Admin@12345", "role": "admin"},
    {"email": "teacher1@college.edu", "full_name": "Demo Teacher One", "password": "Teacher@12345", "role": "teacher"},
    {"email": "teacher2@college.edu", "full_name": "Demo Teacher Two", "password": "Teacher@12345", "role": "teacher"},
    {"email": "student1@college.edu", "full_name": "Demo Student One", "password": "Student@12345", "role": "student"},
    {"email": "student2@college.edu", "full_name": "Demo Student Two", "password": "Student@12345", "role": "student"},
]

CO_DESCRIPTIONS = [
    "Identify core object-oriented programming concepts.",
    "Apply classes, objects, inheritance, and polymorphism.",
    "Design Java programs using interfaces and exception handling.",
    "Analyse program behaviour using arrays, collections, and generics.",
    "Evaluate code quality using object-oriented design principles.",
    "Develop small Java applications for given problem statements.",
]


def _get_or_create(db: Session, model, lookup: dict[str, Any], values: dict[str, Any] | None = None):
    predicates = [getattr(model, key) == value for key, value in lookup.items()]
    existing = db.scalar(select(model).where(*predicates))
    if existing is not None:
        return existing
    instance = model(**{**lookup, **(values or {})})
    db.add(instance)
    db.flush()
    return instance


def seed_database(db: Session | None = None) -> dict[str, Any]:
    owns_session = db is None
    db = db or SessionLocal()
    try:
        if db.scalar(select(User).where(User.email == DEMO_USERS[0]["email"])) is not None:
            return {"already_seeded": True}

        program = _get_or_create(
            db,
            Program,
            {"code": "BCS"},
            {"name": "Bachelor of Computer Science", "is_active": True},
        )
        subject = _get_or_create(
            db,
            Subject,
            {"code": "1BCS302"},
            {
                "name": "Object Oriented Programming with Java",
                "semester": "3",
                "academic_year": "2025-26",
                "is_active": True,
            },
        )

        users: dict[str, User] = {}
        teacher_profiles: dict[str, TeacherProfile] = {}
        student_profiles: dict[str, StudentProfile] = {}
        for index, item in enumerate(DEMO_USERS):
            user = _get_or_create(
                db,
                User,
                {"email": item["email"]},
                {
                    "full_name": item["full_name"],
                    "password_hash": hash_password(item["password"]),
                    "role": item["role"],
                    "is_active": True,
                },
            )
            users[item["role"] + (str(index) if item["role"] in {"teacher", "student"} else "")] = user
            if item["role"] == "teacher":
                code = f"T00{index}"
                teacher_profiles[code] = _get_or_create(
                    db,
                    TeacherProfile,
                    {"user_id": user.id},
                    {"employee_code": code, "department": "Computer Science"},
                )
            if item["role"] == "student":
                roll_no = f"1BCS00{index}"
                student_profiles[roll_no] = _get_or_create(
                    db,
                    StudentProfile,
                    {"user_id": user.id},
                    {
                        "roll_no": roll_no,
                        "program_id": program.id,
                        "batch": "2024-28",
                        "section": "A" if index == 3 else "B",
                    },
                )

        teacher1 = teacher_profiles["T001"]
        teacher2 = teacher_profiles["T002"]
        student1 = student_profiles["1BCS003"]
        student2 = student_profiles["1BCS004"]

        offerings = {}
        for section, teacher, key in (("A", teacher1, "A"), ("B", teacher2, "B")):
            offerings[key] = _get_or_create(
                db,
                CourseOffering,
                {
                    "subject_id": subject.id,
                    "academic_year": "2025-26",
                    "semester": "3",
                    "section": section,
                },
                {
                    "teacher_id": teacher.id,
                    "program_id": program.id,
                    "batch": "2024-28",
                    "is_active": True,
                },
            )

        pos = {}
        for number in range(1, 13):
            code = f"PO{number}"
            pos[code] = _get_or_create(
                db,
                ProgramOutcome,
                {"program_id": program.id, "code": code},
                {"type": "po", "description": f"Program outcome {number}"},
            )
        for number in range(1, 3):
            code = f"PSO{number}"
            pos[code] = _get_or_create(
                db,
                ProgramOutcome,
                {"program_id": program.id, "code": code},
                {"type": "pso", "description": f"Program-specific outcome {number}"},
            )

        po_codes = [f"PO{i}" for i in range(1, 13)] + ["PSO1", "PSO2"]
        for key, offering in offerings.items():
            cos = {}
            for index, description in enumerate(CO_DESCRIPTIONS, start=1):
                code = f"1BCS302.{index}"
                cos[index] = _get_or_create(
                    db,
                    CourseOutcome,
                    {"course_offering_id": offering.id, "code": code},
                    {"description": description, "is_active": True},
                )
            for co_index, co in cos.items():
                for po_index, po_code in enumerate(po_codes, start=1):
                    level = (co_index + po_index) % 4
                    _get_or_create(
                        db,
                        CoPoMap,
                        {
                            "course_offering_id": offering.id,
                            "co_id": co.id,
                            "po_id": pos[po_code].id,
                        },
                        {"level": level},
                    )
            _get_or_create(
                db,
                AttainmentConfig,
                {"course_offering_id": offering.id, "version": 1},
                {
                    "formative_weight_pct": Decimal("50"),
                    "summative_weight_pct": Decimal("50"),
                    "direct_weight_pct": Decimal("90"),
                    "indirect_weight_pct": Decimal("10"),
                    "target_pct": Decimal("60"),
                    "level_1_min_pct": Decimal("50"),
                    "level_2_min_pct": Decimal("60"),
                    "level_3_min_pct": Decimal("70"),
                    "ces_weighted_mode": False,
                },
            )
            if key == "A":
                co_records = cos

        _get_or_create(
            db,
            StudentEnrollment,
            {"student_id": student1.id, "course_offering_id": offerings["A"].id},
            {"enrolled_at": datetime.now(timezone.utc)},
        )
        _get_or_create(
            db,
            StudentEnrollment,
            {"student_id": student2.id, "course_offering_id": offerings["B"].id},
            {"enrolled_at": datetime.now(timezone.utc)},
        )

        template = _get_or_create(
            db,
            TemplateVersion,
            {"code": "marksheet-v1"},
            {
                "page_size": "A4",
                "width_px": 2480,
                "height_px": 3508,
                "qr_region": {"x": 0.72, "y": 0.03, "w": 0.22, "h": 0.10},
                "fiducials": [
                    {"x": 0.04, "y": 0.04, "w": 0.03, "h": 0.03},
                    {"x": 0.93, "y": 0.04, "w": 0.03, "h": 0.03},
                    {"x": 0.04, "y": 0.93, "w": 0.03, "h": 0.03},
                    {"x": 0.93, "y": 0.93, "w": 0.03, "h": 0.03},
                ],
                "digit_boxes": [
                    {"question_no": 1, "sub_question_no": 0, "x": 0.18 + 0.05 * i, "y": 0.30, "w": 0.035, "h": 0.06}
                    for i in range(2)
                ],
                "is_active": True,
            },
        )

        exam = _get_or_create(
            db,
            Exam,
            {"course_offering_id": offerings["A"].id, "name": "CIE-I", "type": "cie1"},
            {
                "max_marks": Decimal("50"),
                "exam_date": datetime.now(timezone.utc).date(),
                "status": "published",
            },
        )
        for question_no, max_marks, co_index in ((1, 10, 1), (2, 15, 2), (3, 10, 3), (4, 15, 4)):
            _get_or_create(
                db,
                ExamQuestion,
                {
                    "exam_id": exam.id,
                    "question_no": question_no,
                    "sub_question_no": 0,
                },
                {
                    "max_marks": Decimal(str(max_marks)),
                    "co_id": co_records[co_index].id,
                    "box_count": 2,
                    "sort_order": question_no,
                },
            )

        _get_or_create(
            db,
            OcrModelVersion,
            {"version": "digit-cnn-v1"},
            {
                "artifact_path": "models/digit-cnn-v1/model.pt",
                "metrics": {"status": "stub", "accuracy": None},
                "is_active": True,
            },
        )

        db.commit()
        return {
            "already_seeded": False,
            "program_id": program.id,
            "subject_id": subject.id,
            "offering_a_id": offerings["A"].id,
            "offering_b_id": offerings["B"].id,
            "exam_id": exam.id,
            "template_id": template.id,
            "student1_id": student1.id,
            "student2_id": student2.id,
        }
    finally:
        if owns_session:
            db.close()


if __name__ == "__main__":
    result = seed_database()
    print(result)
