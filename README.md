# LMS API

A **Learning Management System** backend built with **FastAPI + SQLAlchemy + SQLite**,
containerized with **Docker**, deployable to **Kubernetes**, with file uploads optionally
going to **AWS S3**, and a **GitHub Actions** pipeline that builds/pushes to ECR and deploys to EKS.

## Architecture

The project follows a **modular, layered architecture** so that adding a new feature means
adding a new self-contained folder — `main.py` never has to change.

```
app/
  core/                  Framework-wide plumbing
    config.py            Settings (env vars)
    database.py           SQLAlchemy engine/session + shared declarative Base
    security.py           Password hashing (bcrypt), JWT create/verify, invite tokens

  common/                Cross-cutting building blocks every module reuses
    base_repository.py    AbstractRepository (ABC) + generic SQLAlchemyRepository
    exceptions.py          Framework-agnostic domain errors (NotFoundError, ConflictError, ...)
    exception_handlers.py Maps domain errors -> HTTP status codes
    deps.py                get_current_user / require_role(*roles) FastAPI dependencies
    module_loader.py       Auto-discovers modules' models.py + router.py (see below)

  storage/               Strategy pattern for file uploads
    base.py                Abstract StorageBackend
    local.py               Saves to local disk
    s3.py                  Saves to AWS S3
    factory.py             Picks a backend based on config (get_storage() dependency)

  modules/               One folder per business capability
    auth/                  router.py only: bootstrap-admin, login, accept-invite
    users/                 models, schemas, repository, service, router
    institutions/          models, schemas, repository, service, router
    invitations/           models, schemas, repository, service, router  <- core business rules
    courses/               models, schemas, repository, service, router
    enrollments/            models, schemas, repository, service, router
    content/                models, schemas, repository, service, router (videos + notes)
    assignments/            models, schemas, repository, service, router
    submissions/            models, schemas, repository, service, router

  main.py                 ~15 lines: imports models, creates tables, registers
                           exception handlers, auto-registers every module's router
```

### Design patterns used

- **Repository pattern** — `AbstractRepository` (ABC with abstract methods) defines the
  contract; `SQLAlchemyRepository` is a generic implementation. Each module subclasses it
  and only adds the queries specific to that entity (e.g. `UserRepository.get_by_username`).
- **Service layer** — business logic and permission rules live in `service.py`, and only
  ever raise plain-Python domain exceptions (`app/common/exceptions.py`) — they don't know
  they're running inside FastAPI/HTTP. `exception_handlers.py` is the only place that
  translates those into HTTP status codes.
- **Dependency injection** — routers never construct a service directly. Each module's
  `router.py` defines small `get_x_repository` / `get_x_service` factory functions wired
  through FastAPI's `Depends(...)`, so swapping an implementation (e.g. a different
  repository backend) means changing one factory function, not every route.
- **Strategy pattern for storage** — `StorageBackend` is an abstract base class;
  `LocalStorageBackend` and `S3StorageBackend` are interchangeable implementations chosen
  at runtime by `storage/factory.py` based on whether `AWS_S3_BUCKET` is set. Calling code
  (`ContentService`, `AssignmentService`, `SubmissionService`) only ever depends on the
  abstract interface.
- **Convention-based auto-registration** — `common/module_loader.py` scans `app/modules/`
  with `pkgutil`, imports every `models.py` (so SQLAlchemy sees all tables) and every
  `router.py` (including its `router: APIRouter` on the app). Adding module #10 means
  creating `app/modules/quizzes/{models,schemas,repository,service,router}.py` — nothing
  in `main.py` is touched.

## Roles & onboarding flow

This project implements an **invitation-only** signup model instead of open registration:

1. **Bootstrap**: the very first account created in a fresh system is forced to be an
   **admin**, via `POST /auth/bootstrap-admin`. This endpoint refuses to run a second time
   once any user exists.
2. **Admin creates institutions**: `POST /institutions` (admin-only).
3. **Admin invites**:
   - another **admin** (`POST /invitations` with `role: "admin"`, no institution needed), or
   - an **instructor** into a specific institution (`role: "instructor"`, `institution_id` required).
4. **Instructor invites**: an **instructor** or a **student**, always into their *own*
   institution — they can't specify a different one.
5. **Students cannot invite anyone.**
6. Invitees redeem their invitation with `POST /auth/accept-invite` (`token`, `username`,
   `password`) to actually create their account with the role/institution the invitation specified.
7. **Instructors create courses** (`POST /courses`) — always scoped to their own institution.
8. **Students enroll**, **submit assignments**, and **download notes**; **instructors**
   upload videos/notes/assignments and **grade submissions**.

| Role | Can do |
|---|---|
| Admin | Create institutions; invite admins; invite instructors (to an institution) |
| Instructor | Invite instructors/students (into their own institution); create courses; upload videos/assignments; grade submissions |
| Student | Enroll in courses; submit assignments; download notes |

> Note: there's no email service wired up (small project!) — `POST /invitations` returns the
> invite `token` directly in the response instead of emailing it. In a real deployment you'd
> send that token via email/Slack/etc. and only return a "sent" acknowledgement from the API.

## Auth: access + refresh tokens, and revocation

`POST /auth/login` (and `POST /auth/accept-invite` indirectly, via a subsequent login) returns
**two tokens**, not one:

```json
{
  "access_token": "...",   // short-lived JWT (15 min by default), sent as Authorization: Bearer <token>
  "refresh_token": "...",  // long-lived opaque token (7 days by default), stored server-side
  "token_type": "bearer"
}
```

This exists specifically to limit the damage if a token is ever stolen (leaked in a log,
intercepted, XSS, etc.):

- **`POST /auth/refresh`** `{"refresh_token": "..."}` — exchanges a refresh token for a brand
  new access/refresh pair. The old refresh token is revoked in the same call (rotation), so it
  can only ever be used once.
- **`POST /auth/logout`** `{"refresh_token": "..."}` — revokes one specific session/device.
  Other sessions for the same user are unaffected.
- **`POST /auth/logout-all`** (needs a valid access token, no body) — revokes *every* refresh
  token for the user **and** bumps a `token_version` counter on their account. Every access
  token already issued embeds the `token_version` it was created with, so this instantly
  invalidates every outstanding access token too — even ones that haven't expired yet. Use this
  as the "I think my account was compromised" button.

Why this matters: without `logout-all`, the only way to stop a stolen *access* token from
working is to wait for its (short) expiry. With it, revocation is immediate, at the cost of one
extra integer comparison per request (`common/deps.py` compares the token's `token_version`
claim against the user's current value on every call).

**Limitation to know about**: this is a demo-sized implementation, so a couple of things a
production system would add are out of scope here — hashing the refresh token before storing it
(currently stored as plaintext in `refresh_tokens.token`, same convention as invitation tokens),
and expiring/pruning old revoked rows instead of leaving them in the table indefinitely.

## Run locally

```bash
python3 -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Open http://localhost:8000/docs for interactive Swagger UI.

### Quick end-to-end flow to try it out

```bash
BASE=http://localhost:8000

# 1. Bootstrap the first admin
curl -X POST $BASE/auth/bootstrap-admin -H "Content-Type: application/json" \
  -d '{"username":"admin1","email":"admin1@test.com","password":"pass123"}'

# 2. Login as admin
TOKEN=$(curl -X POST $BASE/auth/login -d "username=admin1&password=pass123" \
  -H "Content-Type: application/x-www-form-urlencoded" | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")

# 3. Create an institution
curl -X POST $BASE/institutions -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"name":"Acme University","description":"..."}'
# -> note the returned "id", use it as institution_id below

# 4. Invite an instructor to that institution
curl -X POST $BASE/invitations -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"email":"inst1@test.com","role":"instructor","institution_id":1}'
# -> note the returned "token"

# 5. Instructor redeems the invite
curl -X POST $BASE/auth/accept-invite -H "Content-Type: application/json" \
  -d '{"token":"<token from step 4>","username":"inst1","password":"pass123"}'

# ... login as instructor, invite a student the same way (POST /invitations, role: "student"),
# create a course (POST /courses), have the student enroll (POST /enrollments/{course_id}),
# upload notes/assignments (POST /content/... , /assignments/...),
# and grade submissions (POST /submissions/{id}/grade).
```

## Run with Docker

```bash
docker compose up --build
```

The SQLite DB file and uploaded files persist in named Docker volumes (`lms-data`, `lms-uploads`).

## Deploy to Kubernetes

The manifests use **Kustomize** (bundled into `kubectl`, no extra install) to support three
environments - `dev`, `staging`, `prod` - as namespaces on one cluster, sharing a common
`k8s/base/` and only overriding what differs per environment:

```
k8s/
  base/                 environment-agnostic: configmap, pvc, deployment, service
  overlays/
    dev/                namespace: lms-dev,     image tag :dev,     NodePort, small resources
    staging/            namespace: lms-staging, image tag :staging, NodePort, prod-like resources
    prod/               namespace: lms-prod,    image tag :prod,    LoadBalancer, largest resources/storage
  secret.example.yaml   template - create the real Secret per-namespace via kubectl, never commit it
```

**For the full step-by-step (EKS cluster creation, ECR, per-namespace secrets, GitHub
Actions wiring, rollback, cost notes), see [`DEPLOYMENT.md`](./DEPLOYMENT.md).**

Quick version, once a cluster/namespace/secret already exist:
```bash
# See exactly what would be applied, before touching the cluster
kubectl kustomize k8s/overlays/dev

# Apply it
kubectl apply -k k8s/overlays/dev
kubectl rollout status deployment/lms-api -n lms-dev
```

Note: this project keeps things intentionally simple by using **SQLite on a PersistentVolume**,
so every environment is fixed at `replicas: 1`. Swap `DATABASE_URL` for Postgres (e.g. AWS RDS)
to scale replicas freely.

## AWS integration

File uploads (videos/notes/assignments/submissions) go to **local disk** by default.
Set these env vars (or the `lms-config`/`lms-secret` K8s objects) to switch to **S3** instead —
no code changes needed, `storage/factory.py` picks it up automatically:

```
AWS_S3_BUCKET=your-bucket-name
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
```

## Testing

```bash
pip install -r requirements-dev.txt
pytest -v
```

Tests use an isolated temp SQLite database per run (never your real `data/lms.db`) and
cover the invitation hierarchy, auth/token lifecycle, and the course/enrollment/content/
submission flows end-to-end through the actual HTTP layer (`fastapi.testclient.TestClient`),
not just the service layer in isolation.

## GitHub Actions CI/CD

Two separate workflows, deliberately decoupled - CI never deploys, deploy never builds:

- **`.github/workflows/ci.yml`** - runs on every push and PR: installs `requirements-dev.txt`,
  runs `pytest`, runs Pyright. On an actual push (not a PR), also builds and pushes an
  immutable `sha-xxxxxxx`-tagged image to ECR.
- **`deploy-dev.yml` / `deploy-staging.yml` / `deploy-prod.yml`** - three separate,
  **manually triggered only** (`workflow_dispatch`) workflows, each its own button in the
  Actions tab (no shared dropdown to mis-click between environments). Each takes an
  `image_tag` (an already-built sha tag) and promotes that exact image into its one fixed
  environment; `deploy-prod.yml` additionally requires `release_version` (validated as a
  real, already-pushed git tag) and uses its own separate IAM credentials + EKS cluster.

This is the "build once, promote the identical artifact everywhere" pattern: the same image
that passes CI on `main` is what eventually reaches production, never rebuilt in between.
Full walkthrough - EKS clusters, ECR, IAM identities, per-namespace Secrets, and the exact
day-to-day sequence of `gh workflow run` commands - is in [`DEPLOYMENT.md`](./DEPLOYMENT.md).

Repo secrets needed: `AWS_ACCESS_KEY_ID_ECR` / `AWS_SECRET_ACCESS_KEY_ECR`,
`AWS_ACCESS_KEY_ID_NONPROD` / `AWS_SECRET_ACCESS_KEY_NONPROD`, and
`AWS_ACCESS_KEY_ID_PROD` / `AWS_SECRET_ACCESS_KEY_PROD` - plus the `<YOUR_ECR_REGISTRY>`
placeholder filled in on each `k8s/overlays/*/kustomization.yaml`.

## Adding a new module

1. Create `app/modules/<name>/` with any of `models.py`, `schemas.py`, `repository.py`,
   `service.py`, `router.py` (only `models.py`/`router.py` are auto-discovered; the others
   are just convention).
2. Define your SQLAlchemy model(s) in `models.py` using the shared `Base` from
   `app.core.database`.
3. Define an `APIRouter` named `router` in `router.py`.
4. That's it — `app/main.py` picks both up automatically on next startup.

## Where to go from here

- Swap SQLite -> PostgreSQL (e.g. RDS) for multi-replica deployments
- Add Alembic migrations instead of `create_all` (needed now that `users`/`refresh_tokens`
  have grown - an existing `data/lms.db` won't pick up new columns/tables automatically;
  delete it in dev to get the new schema)
- Wire up a real email provider (SES/SendGrid) so invitations get emailed instead of returned in the API response
- Hash refresh tokens before storing them (currently plaintext, like invitation tokens)
- Add pagination/filtering on list endpoints
- Add per-course video streaming (signed S3 URLs) instead of raw file paths
- Test coverage is HTTP-layer/integration-style end to end (real thing, but no isolated
  service-layer unit tests with mocked repositories yet) - worth adding for faster,
  more targeted failures as the business logic grows
