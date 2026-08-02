from tests.conftest import accept_invite, create_institution, invite, login, register_first_admin


def build_school(client):
    """Returns (admin_token, institution_id, instructor_token) - a fully invited instructor
    ready to create courses, for tests that don't care about the invitation flow itself."""
    register_first_admin(client)
    admin_token = login(client, "admin1", "pass123")["access_token"]
    institution = create_institution(client, admin_token)
    institution_id = institution["id"]

    invite_resp = invite(client, admin_token, "inst1@test.com", "instructor", institution_id=institution_id)
    accept_invite(client, invite_resp.json()["token"], "inst1")
    instructor_token = login(client, "inst1", "pass123")["access_token"]

    return admin_token, institution_id, instructor_token


def add_student(client, instructor_token, username="stud1", email="stud1@test.com"):
    invite_resp = invite(client, instructor_token, email, "student")
    accept_invite(client, invite_resp.json()["token"], username)
    return login(client, username, "pass123")["access_token"]
