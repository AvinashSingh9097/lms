# Deploying to AWS: dev / staging / prod

This walks through taking the project from "runs on my laptop" to three real environments
on AWS, using the pattern most real teams actually use: **two separate EKS clusters**, not
one shared one:

- **`lms-nonprod-cluster`** - hosts both the `lms-dev` and `lms-staging` namespaces
- **`lms-prod-cluster`** - a fully separate cluster, dedicated to the `lms-prod` namespace

Why two clusters instead of three namespaces on one (which is what an earlier version of
this guide used): namespaces isolate Kubernetes *objects* from each other, but they still
share the same control plane, the same node pool, the same blast radius if something goes
badly wrong at the cluster level (a bad cluster-wide config change, a control plane issue,
a compromised credential with cluster-admin). Two clusters mean a leaked dev credential, a
broken dev experiment, or a control-plane problem on nonprod **cannot reach prod at all** -
not "is blocked by RBAC," but literally has no network path to prod's API server. That's
the actual guarantee teams are buying with the extra cost/complexity.

To make that isolation real rather than nominal, this guide also splits the **IAM
credentials** three ways - one identity that can only push to ECR, one that can only touch
the nonprod cluster, one that can only touch prod. If any single one of these leaks, the
other two are unaffected.

## The deployment flow

CI (`.github/workflows/ci.yml`) and deploy are two **separate** kinds of workflow, on
purpose. CI never deploys anything; deploy never builds anything. Deploy itself is split
into three separate files - `deploy-dev.yml`, `deploy-staging.yml`, `deploy-prod.yml` -
each its own dedicated button in the Actions tab, so there's no dropdown to mis-click
between environments. The only thing connecting CI to any of them is an image tag you pass
by hand - which is exactly what makes "build once, promote the identical artifact through
every environment" a guarantee rather than a hope:

```mermaid
flowchart TD
    A[Feature branch] --> B[Push]
    B --> C[CI: test + build]
    C --> D["Image: sha-abc123"]
    D --> E[Pull Request]
    E --> F[main]
    F --> G[CI: test + build]
    G --> H["Image: sha-xyz789"]
    H --> I["Run 'Deploy - Dev'<br/>image_tag=sha-xyz789"]
    I --> J[QA]
    J --> K["Run 'Deploy - Staging'<br/>image_tag=sha-xyz789"]
    K --> L["git tag v1.0.0<br/>git push origin v1.0.0"]
    L --> M["Run 'Deploy - Production'<br/>image_tag=sha-xyz789, release_version=v1.0.0"]
```

A few things worth being explicit about:

- **The image built from `main` (`sha-xyz789`) is the exact same image deployed to dev,
  staging, and eventually production.** Nothing gets rebuilt in between - every deploy
  workflow only ever runs `kubectl set image ... image_tag`, never `docker build`. If
  dev/staging testing passes, you already know precisely what's going to prod.
- **The git tag doesn't trigger anything by itself.** It exists purely as a human-readable
  release marker and as the thing `deploy-prod.yml` checks actually exists before it'll run
  at all - you still have to manually run "Deploy - Production" afterward with
  `release_version` set to that tag.
- **Feature branch pushes also go through CI** (test + build a `sha-`-tagged image) even
  though nothing ever deploys that image anywhere - this is what gives you a real, pushed
  artifact + a green test run to point at during PR review, before it's anywhere near `main`.

## Prerequisites (install once, locally)

- [AWS CLI v2](https://docs.aws.amazon.com/cli/latest/userguide/getting-started-install.html) - `aws --version`
- [eksctl](https://eksctl.io/installation/) - creates each EKS cluster with one command
- `kubectl` - comes bundled with a `kustomize` implementation (`kubectl apply -k` works out of the box)
- Docker Desktop (already installed, from earlier in this project)
- An AWS account with billing enabled, and admin credentials configured locally for this
  one-time setup: `aws configure` (the *narrower* IAM identities below are what GitHub
  Actions uses day-to-day - your own local admin access is only needed to create things once)

## Step 1: Create an ECR repository (one-time, shared by all environments)

```bash
aws ecr create-repository --repository-name lms-api --region us-east-1
```

Note the `repositoryUri` (e.g. `123456789012.dkr.ecr.us-east-1.amazonaws.com/lms-api`) -
you'll need it below. Also note your account ID (`aws sts get-caller-identity`) for the IAM steps.

## Step 2: Create three narrow IAM identities

Rather than one broad IAM user for everything, create one per job in the pipeline:

```bash
# 1. Can push images to ECR. Never touches Kubernetes at all.
aws iam create-user --user-name lms-ci-ecr-pusher
aws iam attach-user-policy --user-name lms-ci-ecr-pusher \
  --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryFullAccess
aws iam create-access-key --user-name lms-ci-ecr-pusher
# -> save AccessKeyId/SecretAccessKey as AWS_ACCESS_KEY_ID_ECR / AWS_SECRET_ACCESS_KEY_ECR

# 2. Will be granted access to ONLY the nonprod cluster (step 5 below).
aws iam create-user --user-name lms-ci-nonprod-deployer
aws iam create-access-key --user-name lms-ci-nonprod-deployer
# -> save as AWS_ACCESS_KEY_ID_NONPROD / AWS_SECRET_ACCESS_KEY_NONPROD

# 3. Will be granted access to ONLY the prod cluster (step 5 below).
aws iam create-user --user-name lms-ci-prod-deployer
aws iam create-access-key --user-name lms-ci-prod-deployer
# -> save as AWS_ACCESS_KEY_ID_PROD / AWS_SECRET_ACCESS_KEY_PROD
```

Neither deployer user needs any IAM *policy* attached for EKS itself - cluster access is
granted separately, per-cluster, in step 5. That's what makes the isolation real: even if
you (or an automated process) later attach a broad policy to one of these by mistake, the
other cluster still has no entry for that identity at all.

## Step 3: Create the nonprod cluster

```bash
eksctl create cluster \
  --name lms-nonprod-cluster \
  --region us-east-1 \
  --nodegroup-name lms-nonprod-nodes \
  --node-type t3.medium \
  --nodes 1 \
  --nodes-min 1 \
  --nodes-max 2 \
  --managed
```

This hosts both `dev` and `staging` - they're low-traffic and non-critical enough to
comfortably share one small node pool.

## Step 4: Create the prod cluster

```bash
eksctl create cluster \
  --name lms-prod-cluster \
  --region us-east-1 \
  --nodegroup-name lms-prod-nodes \
  --node-type t3.medium \
  --nodes 2 \
  --nodes-min 2 \
  --nodes-max 4 \
  --managed
```

Two nodes minimum here even though the app itself is stuck at `replicas: 1` (the SQLite
constraint) - so a single node failure doesn't take the *node* itself down without a
replacement ready, even if the one app pod still has to reschedule.

Each `eksctl create cluster` takes 15-20 minutes and automatically adds a context to your
local kubeconfig. Check both are there:
```bash
kubectl config get-contexts
```
You'll switch between them with `kubectl config use-context <name>`, or by passing
`--context <name>` on individual commands (used below to stay explicit about which cluster
each command targets).

> **Cost note**: this is now **two** EKS control planes (~$0.10/hour each, ~$146/month
> combined) plus nodes (~$30/month per `t3.medium`, so roughly $30 for nonprod + $60 for
> prod). Call it ~$235-250/month all together - meaningfully more than the single-cluster
> version of this guide. That's the real price of the isolation guarantee described above.
> If you're experimenting rather than running something real, `eksctl delete cluster --name
> lms-nonprod-cluster` when you're not using it and recreate later; treat the prod cluster
> as the one you'd actually keep running continuously.

## Step 5: Grant each deployer IAM identity access to its own cluster only

```bash
# nonprod-deployer gets admin access to the nonprod cluster ONLY
eksctl create iamidentitymapping \
  --cluster lms-nonprod-cluster \
  --region us-east-1 \
  --arn arn:aws:iam::<ACCOUNT_ID>:user/lms-ci-nonprod-deployer \
  --group system:masters \
  --username lms-ci-nonprod-deployer

# prod-deployer gets admin access to the prod cluster ONLY
eksctl create iamidentitymapping \
  --cluster lms-prod-cluster \
  --region us-east-1 \
  --arn arn:aws:iam::<ACCOUNT_ID>:user/lms-ci-prod-deployer \
  --group system:masters \
  --username lms-ci-prod-deployer
```

Notice what's *not* here: there's no command granting `lms-ci-nonprod-deployer` any access
to `lms-prod-cluster`, or vice versa. That absence is the isolation - each identity simply
doesn't exist as far as the other cluster's API server is concerned.

> This grants full cluster-admin (`system:masters`) within each identity's own cluster,
> which is a reasonable starting point given the clusters themselves are already the
> isolation boundary. Scoping this down further to namespace-level RBAC (e.g.
> `nonprod-deployer` can only touch `lms-dev`/`lms-staging`, not arbitrary cluster-wide
> resources) is a legitimate next hardening step, just not one this guide implements by default.

## Step 6: Create namespaces on each cluster

```bash
kubectl --context lms-nonprod-cluster create namespace lms-dev
kubectl --context lms-nonprod-cluster create namespace lms-staging
kubectl --context lms-prod-cluster create namespace lms-prod
```

(`kubectl config get-contexts` from step 4 shows you the exact context names `eksctl`
assigned if these don't match - they're often the cluster's full ARN.)

## Step 7: Create S3 buckets (optional, one per environment)

Same as before - only needed if you want uploads to go to S3 instead of local disk:

```bash
aws s3 mb s3://lms-uploads-dev
aws s3 mb s3://lms-uploads-staging
aws s3 mb s3://lms-uploads-prod
```

These must match `AWS_S3_BUCKET` in each overlay's `k8s/overlays/*/configmap-patch.yaml`.
Skip this and remove those overrides if you'd rather stay on local disk for now.

## Step 8: Create the per-namespace Secret

Same idea as before - every namespace gets its own `SECRET_KEY`, created directly via
`kubectl`, never committed. Just remember to point at the right cluster context first:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"   # run 3x for 3 different keys
```

```bash
kubectl --context lms-nonprod-cluster create secret generic lms-secret \
  --namespace lms-dev \
  --from-literal=SECRET_KEY='<generated value 1>' \
  --from-literal=AWS_ACCESS_KEY_ID='' \
  --from-literal=AWS_SECRET_ACCESS_KEY=''

kubectl --context lms-nonprod-cluster create secret generic lms-secret \
  --namespace lms-staging \
  --from-literal=SECRET_KEY='<generated value 2>' \
  --from-literal=AWS_ACCESS_KEY_ID='' \
  --from-literal=AWS_SECRET_ACCESS_KEY=''

kubectl --context lms-prod-cluster create secret generic lms-secret \
  --namespace lms-prod \
  --from-literal=SECRET_KEY='<generated value 3>' \
  --from-literal=AWS_ACCESS_KEY_ID='<your AWS access key, if using S3>' \
  --from-literal=AWS_SECRET_ACCESS_KEY='<your AWS secret key, if using S3>'
```

## Step 9: Push a first image, then do a first manual deploy per cluster

Push any branch once (even an empty commit) so CI runs and produces a real, immutable image
tag - check the Actions job summary for the exact `sha-xxxxxxx` value, or build it yourself
the same way CI does:

```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <ECR_REGISTRY>

docker build --target prod -t <ECR_REGISTRY>/lms-api:sha-bootstrap0 .
docker push <ECR_REGISTRY>/lms-api:sha-bootstrap0
```

Edit the placeholder registry in each overlay - `k8s/overlays/{dev,staging,prod}/kustomization.yaml`:
```yaml
images:
  - name: lms-api
    newName: <ECR_REGISTRY>/lms-api
    newTag: sha-bootstrap0   # just a bootstrap default - see note below
```

> **Why hardcode a tag here if the deploy workflows take `image_tag` as an input?**
> `kubectl apply -k` needs *some* valid image the first time a namespace's Deployment is
> created, before any deploy has run. Every deploy after that runs `kubectl apply -k`
> (reasserting the full spec, including this default) immediately followed by `kubectl set
> image ... <image_tag from the workflow input>` - so the image actually running is always
> whatever the most recent deploy run specified, regardless of what's sitting in this file.
> Treat this value as "what a namespace falls back to if `kubectl set image` were somehow
> never run," not as something you need to keep updating by hand.

Render before applying, on the correct context each time:
```bash
kubectl --context lms-nonprod-cluster kustomize k8s/overlays/dev
```
Read through it, then apply:
```bash
kubectl --context lms-nonprod-cluster apply -k k8s/overlays/dev
kubectl --context lms-nonprod-cluster rollout status deployment/lms-api -n lms-dev
```

Repeat the same apply for `staging` (still `--context lms-nonprod-cluster`), and for `prod`
apply with `--context lms-prod-cluster`. From here on, every subsequent deploy goes through
the **Deploy workflow** (Step 11), not manual `kubectl` commands.

## Step 10: Reach dev/staging

```bash
kubectl --context lms-nonprod-cluster port-forward -n lms-dev svc/lms-api-service 8000:80
```
`http://localhost:8000/docs` now works like local dev. Same idea for staging, just change
the namespace.

## Step 11: Wire up GitHub Actions

**Repo secrets** (Settings -> Secrets and variables -> Actions) - one pair per identity from
Step 2:
- `AWS_ACCESS_KEY_ID_ECR` / `AWS_SECRET_ACCESS_KEY_ECR` - used by `ci.yml`'s build-and-push job
- `AWS_ACCESS_KEY_ID_NONPROD` / `AWS_SECRET_ACCESS_KEY_NONPROD` - used by `deploy-dev.yml` and `deploy-staging.yml`
- `AWS_ACCESS_KEY_ID_PROD` / `AWS_SECRET_ACCESS_KEY_PROD` - used by `deploy-prod.yml` only

**Four separate workflows, three of which appear as their own dedicated buttons:**

`.github/workflows/ci.yml` runs automatically - every push to any branch runs the test
suite; on an actual push (not a PR) it also builds and pushes a `sha-xxxxxxx`-tagged image.
Nothing to configure here beyond the ECR secret above.

`deploy-dev.yml`, `deploy-staging.yml`, and `deploy-prod.yml` are **never automatic** -
each shows up as its own separate "Run workflow" button in the Actions tab (or via `gh
workflow run deploy-dev.yml -f image_tag=sha-xxxxxxx`, swapping the filename per
environment). No shared dropdown between them - picking the wrong environment means
clicking the wrong button entirely, not mis-selecting an option.

- `deploy-dev.yml` / `deploy-staging.yml`: just take `image_tag` - the exact `sha-xxxxxxx`
  value from a completed CI run you want to promote.
- `deploy-prod.yml`: takes `image_tag` **and** `release_version`, and requires
  `release_version` to be a tag you've already pushed (`git tag v1.0.0 && git push origin
  v1.0.0`) - it verifies this and fails fast if the tag doesn't exist yet.

**Protect production**: Settings -> Environments -> New environment -> name it exactly
`production` -> add required reviewers. `deploy-prod.yml`'s deploy job then has *two*
independent gates before it touches anything: it authenticates as an IAM identity that has
never been granted any access to the nonprod cluster, **and** it pauses for manual approval
in the Actions tab before it runs at all - on top of the release-tag check already covered above.

## Day-to-day workflow

This is the flow diagrammed above, spelled out as commands:

```bash
# 1. Work on a feature branch, push it - CI runs tests and builds sha-abc123
git checkout -b add-quiz-feature
git push -u origin add-quiz-feature
# open a PR into main; CI runs again on the PR

# 2. PR merges into main - CI runs once more on main itself, producing sha-xyz789
#    (check the Actions job summary on that run for the exact tag)

# 3. Manually deploy that exact image to dev
gh workflow run deploy-dev.yml -f image_tag=sha-xyz789
# ... do your QA against lms-dev ...

# 4. Same image, promoted to staging - nothing rebuilt
gh workflow run deploy-staging.yml -f image_tag=sha-xyz789
# ... staging looks good ...

# 5. Cut a release
git tag v1.0.0
git push origin v1.0.0

# 6. Same image again, promoted to production - this pauses for your approval
gh workflow run deploy-prod.yml -f image_tag=sha-xyz789 -f release_version=v1.0.0
```

(No `gh` CLI installed? Same inputs, just as easy to fill in from the Actions tab UI -
click the workflow you want ("Deploy - Dev", "Deploy - Staging", or "Deploy - Production"),
then "Run workflow" shows a small form with these fields.)

## Rolling back

Because every deploy workflow only ever promotes an already-built, immutable `sha-xxxxxxx`
image - never rebuilds one - rolling back is just running the same workflow again with an
older tag:

```bash
gh workflow run deploy-prod.yml -f image_tag=sha-<previous-good-sha> -f release_version=v1.0.0
```

(`release_version` here is just a label for the annotation on the Deployment - reuse the
current one, or note it as a rollback in whatever release-tracking process you use.) This
goes through the exact same approval gate as any other production deploy - a rollback is not
a special, faster path, which is deliberate.

## What's deliberately simple here (and the honest next steps)

- **`system:masters` per identity, not fine-grained RBAC** - the cluster boundary is doing
  the isolation work here; scoping each deployer down to only its intended namespaces
  (rather than full cluster-admin within its own cluster) is a further hardening step, not
  implemented by default.
- **No Ingress/ALB Controller, no TLS** - prod uses a plain HTTP `LoadBalancer`. Adding a
  domain (Route53) + certificate (ACM) is the natural next step before this touches real users.
- **Still SQLite** - every namespace is still `replicas: 1`. Moving to RDS Postgres is what
  unlocks multiple replicas and zero-downtime deploys.
- **Two clusters in one AWS account** - real network isolation (separate VPCs with no
  peering, or separate AWS accounts entirely via AWS Organizations) is the next level up
  from what's here, if the goal is "a compromised nonprod credential can't even see that
  prod's VPC exists," not just "can't authenticate to it."
- **No automatic rollback on a failed rollout** - `kubectl rollout status` will fail the
  workflow if the new pods never become healthy, so you'll know immediately, but nothing
  automatically reverts to the previous image for you. That's a manual "Rolling back" step
  (above), not something the deploy workflows do on your behalf.
- **`workflow_dispatch` trusts whatever `image_tag` you type in** - there's no check that
  the tag you're promoting to `staging` is the same one that was actually tested in `dev`,
  beyond your own discipline in copying it correctly between runs. `kubectl set image` will
  fail loudly if the tag simply doesn't exist in ECR, but it can't catch "right tag, wrong
  environment" typos. A stronger version of this pipeline would have each Deploy run record
  its `image_tag` somewhere (a GitHub Deployment, a status file) so the next stage could
  read it back automatically instead of a human retyping it.
