from tests.conftest import (
    accept_invite,
    auth_header,
    create_institution,
    invite,
    login,
    register_first_admin,
)


def _bootstrap_admin_with_institution(client):
    register_first_admin(client)
    tokens = login(client, "admin1", "pass123")
    institution = create_institution(client, tokens["access_token"])
    return tokens["access_token"], institution["id"]


def test_admin_can_invite_another_admin_without_institution(client):
    admin_token, _ = _bootstrap_admin_with_institution(client)
    resp = invite(client, admin_token, "admin2@test.com", "admin")
    assert resp.status_code == 200
    assert resp.json()["institution_id"] is None


def test_admin_inviting_instructor_requires_institution_id(client):
    admin_token, _ = _bootstrap_admin_with_institution(client)
    resp = invite(client, admin_token, "inst1@test.com", "instructor")
    assert resp.status_code == 400


def test_admin_can_invite_instructor_with_institution_id(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    resp = invite(client, admin_token, "inst1@test.com", "instructor", institution_id=institution_id)
    assert resp.status_code == 200
    assert resp.json()["institution_id"] == institution_id


def test_admin_cannot_invite_a_student_directly(client):
    admin_token, _ = _bootstrap_admin_with_institution(client)
    resp = invite(client, admin_token, "stud1@test.com", "student")
    assert resp.status_code == 403


def test_invite_to_nonexistent_institution_is_404(client):
    admin_token, _ = _bootstrap_admin_with_institution(client)
    resp = invite(client, admin_token, "inst1@test.com", "instructor", institution_id=99999)
    assert resp.status_code == 404


def _make_instructor(client, admin_token, institution_id, email="inst1@test.com", username="inst1"):
    invite_resp = invite(client, admin_token, email, "instructor", institution_id=institution_id)
    token = invite_resp.json()["token"]
    accept_invite(client, token, username)
    return login(client, username, "pass123")["access_token"]


def test_instructor_can_invite_student_into_own_institution(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    instructor_token = _make_instructor(client, admin_token, institution_id)

    resp = invite(client, instructor_token, "stud1@test.com", "student")
    assert resp.status_code == 200
    # institution_id is auto-filled from the instructor's own institution, not user-supplied
    assert resp.json()["institution_id"] == institution_id


def test_instructor_cannot_invite_an_admin(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    instructor_token = _make_instructor(client, admin_token, institution_id)

    resp = invite(client, instructor_token, "sneaky@test.com", "admin")
    assert resp.status_code == 403


def test_student_cannot_invite_anyone(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    instructor_token = _make_instructor(client, admin_token, institution_id)

    student_invite = invite(client, instructor_token, "stud1@test.com", "student")
    student_token_value = student_invite.json()["token"]
    accept_invite(client, student_token_value, "stud1")
    student_token = login(client, "stud1", "pass123")["access_token"]

    resp = invite(client, student_token, "another@test.com", "student")
    assert resp.status_code == 403


def test_invitation_token_cannot_be_reused(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    invite_resp = invite(client, admin_token, "inst1@test.com", "instructor", institution_id=institution_id)
    token = invite_resp.json()["token"]

    accept_invite(client, token, "inst1")

    resp = client.post(
        "/auth/accept-invite",
        json={"token": token, "username": "inst1_again", "password": "pass123"},
    )
    assert resp.status_code == 400


def test_only_admin_can_create_institution(client):
    admin_token, institution_id = _bootstrap_admin_with_institution(client)
    instructor_token = _make_instructor(client, admin_token, institution_id)

    resp = client.post(
        "/institutions",
        headers=auth_header(instructor_token),
        json={"name": "Rogue University"},
    )
    assert resp.status_code == 403
