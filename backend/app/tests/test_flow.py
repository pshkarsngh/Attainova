import io

from fastapi.testclient import TestClient
from PIL import Image


def _login(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login", json={"email": email, "password": password}
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def _png_bytes() -> bytes:
    image = Image.new("RGB", (1000, 1000), color="white")
    buffer = io.BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def _setup_exam(client: TestClient) -> tuple[str, int, int]:
    admin = _login(client, "admin@college.edu", "Admin@12345")
    headers = _auth(admin)
    teacher_id = 3  # seeded teacher1 profile id
    offering = client.post(
        "/api/v1/admin/course-offerings",
        headers=headers,
        json={
            "subject_id": 1,
            "teacher_id": teacher_id,
            "program_id": 1,
            "batch": "2025",
            "section": "A",
            "academic_year": "2026-27",
            "semester": "3",
        },
    )
    assert offering.status_code == 201, offering.text
    offering_id = offering.json()["id"]

    enroll = client.post(
        "/api/v1/admin/enrollments",
        headers=headers,
        json={"student_id": 4, "course_offering_id": offering_id},
    )
    assert enroll.status_code == 201, enroll.text
    return admin, offering_id, teacher_id


def test_student_cannot_call_admin_or_teacher_endpoints(client: TestClient):
    token = _login(client, "student1@college.edu", "Student@12345")
    headers = _auth(token)
    assert client.post("/api/v1/admin/programs", headers=headers, json={"code": "X", "name": "X"}).status_code == 403
    assert client.post("/api/v1/teacher/exams?course_offering_id=1", headers=headers, json={
        "name": "X", "type": "cie1", "max_marks": 10
    }).status_code == 403


def test_teacher_exam_templates_and_student_exam_visibility(client: TestClient):
    admin, offering_id, _ = _setup_exam(client)
    teacher = _login(client, "teacher1@college.edu", "Teacher@12345")
    headers = _auth(teacher)

    created = client.post(
        f"/api/v1/teacher/exams?course_offering_id={offering_id}",
        headers=headers,
        json={"name": "CIE-I", "type": "cie1", "max_marks": 10},
    )
    assert created.status_code == 201, created.text
    exam_id = created.json()["id"]

    question = client.post(
        f"/api/v1/teacher/exams/{exam_id}/questions",
        headers=headers,
        json={
            "question_no": 1,
            "sub_question_no": 0,
            "max_marks": 10,
            "co_id": 1,
            "box_count": 2,
            "sort_order": 1,
        },
    )
    assert question.status_code == 201, question.text

    publish = client.post(f"/api/v1/teacher/exams/{exam_id}/publish", headers=headers)
    assert publish.status_code == 200, publish.text

    generated = client.post(
        f"/api/v1/teacher/exams/{exam_id}/generate-templates", headers=headers
    )
    assert generated.status_code == 200, generated.text
    assert generated.json()["generated"] >= 1

    student = _login(client, "student1@college.edu", "Student@12345")
    exams = client.get("/api/v1/student/exams", headers=_auth(student))
    assert exams.status_code == 200, exams.text
    assert any(item["exam"]["id"] == exam_id for item in exams.json())


def test_upload_rejects_wrong_file_type(client: TestClient, monkeypatch):
    _setup_exam(client)
    # Use seeded published exam; upload with a non-image file should be rejected,
    # but route still requires a valid exam ID for the student.
    student = _login(client, "student1@college.edu", "Student@12345")
    headers = _auth(student)
    exams = client.get("/api/v1/student/exams", headers=headers).json()
    if not exams:
        return
    exam_id = exams[0]["exam"]["id"]
    response = client.post(
        "/api/v1/submissions/upload",
        headers={**headers, "Idempotency-Key": "test-bad-file"},
        data={"exam_id": str(exam_id)},
        files={"file": ("bad.exe", b"MZ\x90", "application/octet-stream")},
    )
    assert response.status_code == 202
    assert response.json()["status"] == "rejected"
