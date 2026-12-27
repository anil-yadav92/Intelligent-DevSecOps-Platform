# Intelligent DevSecOps Automation Platform

An academic DevSecOps prototype. The Flask app, SQLite APIs, automated tests, and local Docker image are verified. GitHub Actions, security scanning, Kubernetes, Terraform/AWS, and monitoring files provide integration templates; see each section for what has and has not been run.

## Project Structure

- `app/` — Flask application, templates, static files, and SQLite models
- `tests/` — Pytest unit and API tests
- `kubernetes/` — namespace, deployment, service, HPA, ConfigMap, and Secret
- `terraform/` — AWS VPC and EKS Infrastructure as Code
- `monitoring/` — Prometheus, Grafana, Loki, and Alloy local observability
- `security/` — Gitleaks and SonarQube configuration
- `docs/` — report and test plan
- `scripts/` — Windows setup, run, deployment, and rollback commands
- `.github/workflows/` — CI and security pipelines

## Verified Application Results

Latest local pytest result: **13 tests passed** with **87% statement coverage**.

## GitHub Actions CI

The workflow at `.github/workflows/ci.yml` runs automatically on every push and pull request. It:

1. Installs the Python dependencies and runs pytest with coverage.
2. Uploads the JUnit and coverage reports as workflow artifacts.
3. Scans the checked-out Git history for secrets with Gitleaks.
4. Builds the Docker image after tests and the secret scan pass. Pull requests build without publishing; pushes to `main` publish tags to GitHub Container Registry (GHCR).
5. Scans the built image with Trivy and blocks publishing when fixed HIGH or CRITICAL vulnerabilities remain.
6. Runs SonarQube Cloud analysis when `SONAR_ORGANIZATION` (repository variable) and `SONAR_TOKEN` (repository secret) are configured.

The GitHub repository is [anil-yadav92/Intelligent-DevSecOps-Platform](https://github.com/anil-yadav92/Intelligent-DevSecOps-Platform). The published image is `ghcr.io/anil-yadav92/intelligent-devsecops-platform`, tagged with the commit SHA, branch name, and `latest` on `main`. GitHub Actions uses the repository's `GITHUB_TOKEN`; no registry password is stored in the repository.

Open the repository's **Actions** tab to show test, secret-scan, Trivy, and Docker build/publish results. Download `pytest-reports` to inspect test and coverage reports. To enable SonarQube Cloud, create the project with key `intelligent-devsecops-platform`, add its organization key as the `SONAR_ORGANIZATION` repository variable, and add the generated token as the `SONAR_TOKEN` Actions secret. SonarQube remains optional until those settings are configured.

## Run Locally

Open PowerShell in the project directory:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pytest -q
python -m app.app
```

Open:

- http://127.0.0.1:5000/
- http://127.0.0.1:5000/about
- http://127.0.0.1:5000/health
- http://127.0.0.1:5000/ready
- http://127.0.0.1:5000/api/status
- http://127.0.0.1:5000/metrics

## Run with Docker

Use Docker Desktop and PowerShell:

```powershell
$env:PATH = "C:\Program Files\Docker\Docker\resources\bin;" + $env:PATH
docker compose up --build
```

Stop it with:

```powershell
docker compose down
```

### Local monitoring stack

Start the app with Prometheus, Grafana, Loki, and Grafana Alloy:

```powershell
docker compose --profile monitoring up --build -d
```

Open Prometheus at http://127.0.0.1:9090 and Grafana at http://127.0.0.1:3000. Grafana's local demo login is `admin` / `devsecops-local-only`; change it before exposing the stack beyond your own machine. The `DevSecOps` dashboard is provisioned automatically. Alloy reads application logs from the shared Docker volume and forwards them to Loki without mounting the Docker socket.

Loki is a log-storage API, not a website: `http://127.0.0.1:3100/` returning **404** is expected. Check its health at http://127.0.0.1:3100/ready and browse logs in Grafana's **DevSecOps** dashboard or **Explore → Loki**.

Stop the stack with `docker compose --profile monitoring down`. Named database, logs, and Grafana data volumes are retained.

## Run with Kubernetes

The Kubernetes deployment uses PostgreSQL with a persistent volume so scaling the Flask pods does not split data across separate SQLite files. The checked-in Kubernetes Secret contains **local demo credentials only**; replace them before using a shared or production cluster. Build and load the app image locally, then install the manifests:

```powershell
minikube start --driver=docker
docker build -t ghcr.io/anil-yadav92/intelligent-devsecops-platform:latest .
minikube image load ghcr.io/anil-yadav92/intelligent-devsecops-platform:latest
kubectl apply -f kubernetes\namespace.yaml
kubectl apply -f kubernetes\configmap.yaml
kubectl apply -f kubernetes\secret.yaml
kubectl apply -f kubernetes\postgres.yaml
kubectl rollout status statefulset/postgres -n devsecops --timeout=180s
kubectl apply -f kubernetes\deployment.yaml
kubectl apply -f kubernetes\service.yaml
minikube addons enable metrics-server
kubectl apply -f kubernetes\hpa.yaml
kubectl rollout status deployment/devsecops-app -n devsecops
minikube service devsecops-service -n devsecops
```

Inspect pod and autoscaling status with `kubectl get pods,hpa -n devsecops`. HPA scaling requires the metrics-server addon and sufficient cluster resources.

## Kubernetes Rollback

The deployment script waits for the rollout to become healthy. If it times out, it restores the previous revision and records an `automatic_rollback` event in the recovery history. A failed rollout still exits with an error, even when recovery succeeds. A first deployment has no previous revision to restore.

```powershell
.\scripts\deploy.ps1
```

To manually restore a previous revision:

```powershell
.\scripts\rollback.ps1
```

The manual rollback script also records a `manual_rollback` event after the restored revision becomes healthy.

## CI/CD

The GitHub Actions workflow runs tests and security checks on pushes and pull requests, then publishes a Trivy-clean container to GHCR on pushes to `main`. It does not automatically deploy to Kubernetes because no cluster credentials or deployment target are configured. To deploy to a configured cluster, run `.\scripts\deploy.ps1` (or pass an image tag); an unhealthy rollout triggers an automatic rollback and recovery-history event.

## AWS/Terraform

Terraform formatting and validation have passed. The Terraform files define a billable AWS EKS environment and have **not** been applied. Plan/apply only after reviewing the estimated costs and explicitly approving AWS resource creation.

```powershell
terraform -chdir=terraform init
terraform -chdir=terraform validate
terraform -chdir=terraform plan -var-file=development.tfvars.example
```

Only run `apply` after explicit cost approval and AWS CLI authentication:

```powershell
terraform -chdir=terraform apply -var-file=development.tfvars.example
terraform -chdir=terraform destroy -var-file=development.tfvars.example
```

## Security

- Gitleaks scans Git history and source for secrets; Trivy blocks GHCR publishing on fixed HIGH or CRITICAL image findings.
- SonarQube Cloud is optional and runs only after repository settings and secret are configured.
- The Kubernetes secret is a local demo template, not a production secret. Replace it with credentials managed outside source control before sharing/deploying.
- Terraform/AWS deployment is not included in local verification because it creates billable cloud resources.
