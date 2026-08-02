from tests.conftest import auth_header
from tests.helpers import add_student, build_school


def test_instructor_can_create_course_in_own_institution(client):
    _, institution_id, instructor_token = build_school(client)

    resp = client.post(
        "/courses",
        headers=auth_header(instructor_token),
        json={"title": "Intro to Python", "description": "basics"},
    )
    assert resp.status_code == 200
    body = resp.json()
    assert body["institution_id"] == institution_id


def test_student_cannot_create_course(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)

    resp = client.post(
        "/courses",
        headers=auth_header(student_token),
        json={"title": "Hacked course"},
    )
    assert resp.status_code == 403


def test_student_can_enroll_in_a_course(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)

    course_id = client.post(
        "/courses", headers=auth_header(instructor_token), json={"title": "Intro to Python"}
    ).json()["id"]

    resp = client.post(f"/enrollments/{course_id}", headers=auth_header(student_token))
    assert resp.status_code == 200
    assert resp.json()["course_id"] == course_id


def test_cannot_enroll_twice_in_same_course(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)
    course_id = client.post(
        "/courses", headers=auth_header(instructor_token), json={"title": "Intro to Python"}
    ).json()["id"]

    client.post(f"/enrollments/{course_id}", headers=auth_header(student_token))
    resp = client.post(f"/enrollments/{course_id}", headers=auth_header(student_token))
    assert resp.status_code == 409


def test_enrolling_in_nonexistent_course_is_404(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)

    resp = client.post("/enrollments/99999", headers=auth_header(student_token))
    assert resp.status_code == 404
