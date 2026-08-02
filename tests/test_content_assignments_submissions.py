from tests.conftest import auth_header
from tests.helpers import add_student, build_school


def _create_course(client, instructor_token, title="Intro to Python"):
    return client.post(
        "/courses", headers=auth_header(instructor_token), json={"title": title}
    ).json()["id"]


def test_instructor_can_upload_note_to_own_course(client):
    _, _, instructor_token = build_school(client)
    course_id = _create_course(client, instructor_token)

    resp = client.post(
        f"/content/courses/{course_id}/notes",
        headers=auth_header(instructor_token),
        data={"title": "Week 1 notes"},
        files={"file": ("notes.txt", b"hello notes", "text/plain")},
    )
    assert resp.status_code == 200
    assert resp.json()["title"] == "Week 1 notes"


def test_instructor_cannot_upload_to_a_course_they_do_not_own(client):
    _, institution_id, instructor_token = build_school(client)
    course_id = _create_course(client, instructor_token)

    # A second instructor in the same institution, different course ownership
    from tests.conftest import accept_invite, invite, login

    invite_resp = invite(client, instructor_token, "inst2@test.com", "instructor")
    accept_invite(client, invite_resp.json()["token"], "inst2")
    other_instructor_token = login(client, "inst2", "pass123")["access_token"]

    resp = client.post(
        f"/content/courses/{course_id}/notes",
        headers=auth_header(other_instructor_token),
        data={"title": "Sneaky notes"},
        files={"file": ("notes.txt", b"data", "text/plain")},
    )
    assert resp.status_code == 404


def test_student_must_be_enrolled_to_list_notes(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)
    course_id = _create_course(client, instructor_token)
    client.post(
        f"/content/courses/{course_id}/notes",
        headers=auth_header(instructor_token),
        data={"title": "Week 1 notes"},
        files={"file": ("notes.txt", b"hello notes", "text/plain")},
    )

    # Not enrolled yet
    resp = client.get(f"/content/courses/{course_id}/notes", headers=auth_header(student_token))
    assert resp.status_code == 404

    # Enroll, then it works
    client.post(f"/enrollments/{course_id}", headers=auth_header(student_token))
    resp = client.get(f"/content/courses/{course_id}/notes", headers=auth_header(student_token))
    assert resp.status_code == 200
    assert len(resp.json()) == 1


def test_full_assignment_submit_and_grade_flow(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)
    course_id = _create_course(client, instructor_token)
    client.post(f"/enrollments/{course_id}", headers=auth_header(student_token))

    assignment_resp = client.post(
        f"/assignments/courses/{course_id}",
        headers=auth_header(instructor_token),
        data={"title": "HW1", "description": "Do the thing"},
    )
    assert assignment_resp.status_code == 200
    assignment_id = assignment_resp.json()["id"]

    submit_resp = client.post(
        f"/submissions/assignments/{assignment_id}",
        headers=auth_header(student_token),
        files={"file": ("submission.txt", b"my work", "text/plain")},
    )
    assert submit_resp.status_code == 200
    submission_id = submit_resp.json()["id"]
    assert submit_resp.json()["grade"] is None

    list_resp = client.get(
        f"/submissions/assignments/{assignment_id}", headers=auth_header(instructor_token)
    )
    assert list_resp.status_code == 200
    assert len(list_resp.json()) == 1

    grade_resp = client.post(
        f"/submissions/{submission_id}/grade",
        headers=auth_header(instructor_token),
        json={"grade": 95, "feedback": "Great job"},
    )
    assert grade_resp.status_code == 200
    assert grade_resp.json()["grade"] == 95.0
    assert grade_resp.json()["feedback"] == "Great job"


def test_unenrolled_student_cannot_submit_assignment(client):
    _, _, instructor_token = build_school(client)
    student_token = add_student(client, instructor_token)
    course_id = _create_course(client, instructor_token)
    # student never enrolls

    assignment_id = client.post(
        f"/assignments/courses/{course_id}",
        headers=auth_header(instructor_token),
        data={"title": "HW1", "description": "Do the thing"},
    ).json()["id"]

    resp = client.post(
        f"/submissions/assignments/{assignment_id}",
        headers=auth_header(student_token),
        files={"file": ("submission.txt", b"my work", "text/plain")},
    )
    assert resp.status_code == 404
