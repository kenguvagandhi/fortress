# Fortress

A small FastAPI service with a simple, secure path from commit to Kubernetes.

```
git push ──► GitHub Actions ──► GHCR: image + k8s/ package ──► Argo CD ──► kind cluster
             tests, pip-audit,  (trivy scan before push)
             bandit, gitleaks
```

## What each part does

| Path | Purpose |
|---|---|
| `app/main.py` | The service: `GET /healthz`, `GET /items` |
| `app/test_main.py` | Tests |
| `Dockerfile` | Image that runs as a non-root user |
| `.github/workflows/ci.yml` | The pipeline |
| `k8s/` | Deployment + Service. `kustomization.yaml` holds the image tag |
| `argocd/app.yaml` | Tells Argo CD to deploy the `fortress-manifests` package from GHCR |
| `kind-config.yaml` | Local cluster |

## The pipeline

On every push and pull request:
1. **pytest** runs the tests.
2. **pip-audit** checks for dependencies with known vulnerabilities.
3. **bandit** looks for insecure Python code.
4. **gitleaks** looks for passwords or keys committed to git.

On push to `main` only, if the checks above pass:

5. The image is built.
6. **trivy** scans the image and stops the release on HIGH/CRITICAL issues.
7. The image is pushed to GHCR for both Intel/AMD and ARM (Apple-chip Macs).
8. The new tag is committed to `k8s/kustomization.yaml`, and `k8s/` is published to GHCR as `fortress-manifests` (tags: the commit and `latest`).

Argo CD picks up the new `latest` package (it checks every few minutes) and deploys it. CI never gets access to the cluster.

### Why the SHA-256 workarounds
This repo uses Git's SHA-256 object format. Two tools don't support it yet:
- **`actions/checkout`**: the workflow checks out with plain `git` commands instead.
- **Argo CD**: its git client fails on SHA-256 repos, so it reads `k8s/` from the GHCR package rather than from git.

If the repo is ever moved to the standard SHA-1 format, both workarounds can be removed.

## Setup

**1. Push to GitHub.** The repo is `https://github.com/kenguvagandhi/fortress` (SHA-256 format). Both packages, `fortress` and `fortress-manifests`, must be **public** so kind and Argo CD can read them without credentials (GitHub → your profile → Packages → package → Package settings).

**2. Start the cluster and Argo CD.** You'll need Docker Desktop (running), plus kind and kubectl. Here they're installed in `~/.local/bin`.
```bash
kind create cluster --config kind-config.yaml
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server
kubectl apply -f argocd/app.yaml
```

**3. Check it.**
```bash
kubectl -n argocd get application fortress   # SYNC STATUS: Synced, HEALTH: Healthy
kubectl -n fortress get pods
kubectl -n fortress port-forward svc/fortress 8080:80
curl localhost:8080/healthz      # {"status":"ok"}
```

## Run the checks locally
```bash
python3 -m venv .venv && . .venv/bin/activate
pip install -r requirements-dev.txt
pytest -q && pip-audit -r requirements.txt && bandit -r app -x app/test_main.py
```

## Prove the gates work
On a branch, add a line like `aws_secret_access_key = "AKIA..."` or pin an old vulnerable package. Open a PR, and the `checks` job fails.
