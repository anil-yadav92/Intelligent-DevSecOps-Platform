# Intelligent DevSecOps Automation Platform

An academic DevSecOps prototype. The Flask app, SQLite APIs, automated tests, and local Docker image are verified. GitHub Actions, security scanning, Kubernetes, Terraform/AWS, and monitoring files provide integration templates; see each section for what has and has not been run.

## Project Structure

- `app/` — Flask application, templates, static files, and SQLite models
- `tests/` — Pytest unit and API tests
- `kubernetes/` — namespace, deployment, service, HPA, ConfigMap, and Secret
- `terraform/` — AWS VPC and EKS Infrastructure as Code
- `monitoring/` — Prometheus configuration, rules, and Grafana dashboard
- `security/` — Gitleaks and SonarQube configuration
- `docs/` — report and test plan
- `scripts/` — Windows setup, run, deployment, and rollback commands
- `.github/workflows/` — CI and security pipelines

## Verified Application Results

Latest local pytest result: **12 tests passed** with **89% statement coverage**.

## GitHub Actions CI

The workflow at `.github/workflows/ci.yml` runs automatically on every push and pull request. It:

1. Installs the Python dependencies and runs pytest with coverage.
2. Uploads the JUnit and coverage reports as workflow artifacts.
3. Scans the checked-out Git history for secrets with Gitleaks.
4. Builds the Docker image after tests and the secret scan pass. Pull requests build without publishing; pushes to `main` publish tags to GitHub Container Registry (GHCR).

The published image is `ghcr.io/anil-yadav92/intelligent-devsecops-platform`, tagged with the commit SHA, branch name, and `latest` on `main`. GitHub Actions uses the repository's `GITHUB_TOKEN`; no registry password is stored in the repository.

To run it on GitHub:

1. Create an empty repository on GitHub. Do not add a README or other starter files.
2. In PowerShell, from this project folder, configure your Git identity if needed:

   ```powershell
   git config --global user.name "Your Name"
   git config --global user.email "your-github-email@example.com"
   ```

3. Stage the project source and configuration files:

   ```powershell
   git add .github app docs kubernetes monitoring scripts security terraform tests .dockerignore .env.example .gitignore Dockerfile README.md docker-compose.yml pytest.ini requirements.txt
   git commit -m "Add DevSecOps platform and CI workflow"
   ```

4. Replace `OWNER` and `REPOSITORY` with your GitHub account/repository:

   ```powershell
   git remote add origin https://github.com/OWNER/REPOSITORY.git
   git branch -M main
   git push -u origin main
   ```

5. Open the repository's **Actions** tab. The `DevSecOps CI` workflow should start. Open that run to show test, secret-scan, and Docker build/publish results. Download `pytest-reports` to inspect test and coverage reports. Confirm the image under the repository owner's **Packages** list.

GitHub authentication is handled by Git Credential Manager when prompted. Never put a password or token directly in a command or source file. A workflow run can be verified from the repository's **Actions** tab after pushing.

## Run Locally

Open PowerShell in the project directory:

```powershell
py -3.10 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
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

The Docker build is verified to be executable. Use Docker Desktop and PowerShell:

```powershell
$env:PATH = "C:\Program Files\Docker\Docker\resources\bin;" + $env:PATH
docker compose up --build
```

Stop it with:

```powershell
docker compose down
```

## Run with Kubernetes

Install Minikube and Kubectl, then run:

```powershell
minikube start --driver=docker
kubectl apply -f kubernetes\namespace.yaml
kubectl apply -f kubernetes\configmap.yaml
kubectl apply -f kubernetes\secret.yaml
kubectl apply -f kubernetes\deployment.yaml
kubectl apply -f kubernetes\service.yaml
kubectl apply -f kubernetes\hpa.yaml
kubectl rollout status deployment/devsecops-app -n devsecops
minikube service devsecops-service -n devsecops
```

Replace `CHANGE_ME` in `kubernetes/deployment.yaml` with a real GHCR image name before deployment.

## Kubernetes Rollback

After a Kubernetes deployment exists, this command asks Kubernetes to restore the previous rollout revision. It is a manual command, not an automatic application health-triggered rollback:

```powershell
.\scripts\rollback.ps1
```

## CI/CD

The GitHub Actions CI workflow runs tests and Gitleaks on pushes and pull requests. It builds a Docker image for both, but publishes to GHCR only on pushes to `main`. It does not deploy the application. The separate Trivy workflow is manual/scheduled and has not been verified on GitHub. Do not commit AWS credentials or application secrets.

## AWS/Terraform

The Terraform files define a billable AWS EKS environment. They have not been applied.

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

- Gitleaks scans Git history and source for secrets.
- Trivy scans the built container.
- SonarQube receives source and coverage information.
- Security thresholds must be reviewed before allowing production deployment.
