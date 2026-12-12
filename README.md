# Fortress

A small FastAPI service with a simple, secure path from commit to Kubernetes.

```
git push ──► GitHub Actions ──► GHCR image ──► tag committed to k8s/ ──► Argo CD ──► kind cluster
             tests, pip-audit,  (trivy scan
             bandit, gitleaks    before push)
```

## What each part does

| Path | Purpose |
|---|---|
| `app/main.py` | The service: `GET /healthz`, `GET /items` |
| `app/test_main.py` | Tests |
| `Dockerfile` | Image that runs as a non-root user |
| `.github/workflows/ci.yml` | The pipeline |
| `k8s/` | Deployment + Service. `kustomization.yaml` holds the image tag |
| `argocd/app.yaml` | Tells Argo CD to deploy `k8s/` from `main` |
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
7. The image is pushed to GHCR, and the new tag is committed to `k8s/kustomization.yaml`.

Argo CD sees that commit and deploys it. CI never gets access to the cluster.

## Setup

**1. Create the repo and push.**
```bash
git init -b main && git add . && git commit -m "Fortress initial"
git remote add origin https://github.com/kenguvagandhi/fortress.git
git push -u origin main
```
Once the first run finishes, open the package page (GitHub → your profile → Packages → fortress → Package settings) and set the visibility to **Public**. That lets kind pull the image without credentials.

**2. Start the cluster and Argo CD.** You'll need Docker, kind and kubectl (`brew install kind kubectl`, plus Docker Desktop).
```bash
kind create cluster --config kind-config.yaml
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl -n argocd rollout status deploy/argocd-server
kubectl apply -f argocd/app.yaml
```

**3. Check it.**
```bash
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
