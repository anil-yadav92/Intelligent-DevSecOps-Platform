# Intelligent DevSecOps Automation Platform

## Abstract
This project demonstrates an automated and observable software delivery lifecycle. A Flask application is tested, analyzed, containerized, deployed to Kubernetes, monitored, and recovered using open DevSecOps tools.

## Problem Statement
Traditional manual deployment can introduce untested code, secrets, vulnerable dependencies, configuration errors, and long recovery times.

## Objectives
- Automate build, test, security, and deployment activities.
- Containerize the application consistently.
- Deploy with Kubernetes rolling updates and health probes.
- Collect application and infrastructure metrics.
- Detect failures and demonstrate rollback.
- Keep deployment decisions auditable through reports and logs.

## Proposed Architecture
Developer -> GitHub -> GitHub Actions -> Tests/Sonar/Gitleaks/Trivy -> GHCR -> Kubernetes -> Prometheus/Grafana/Loki/Alertmanager -> Dashboard and rollback.

## Modules
1. Flask application and SQLite database.
2. Pytest unit/API/database tests.
3. GitHub Actions CI and security gates.
4. Docker multi-stage image.
5. Terraform AWS EKS template.
6. Kubernetes deployment, service, HPA, ConfigMap, and Secret.
7. Prometheus metrics, Grafana dashboard, Loki logging, and alerts.
8. Health-based Kubernetes recovery and revision rollback.

## AWS Cost Notice
The Terraform configuration describes an EKS cluster and worker nodes. These resources are billable. Do not run `terraform apply` until AWS credentials and cost approval are provided. Estimated cost varies by region and usage; verify the AWS Pricing Calculator and destroy resources immediately after demonstration.

## Limitations
- SQLite is suitable for local demonstration, not horizontal Kubernetes persistence.
- The Kubernetes manifest uses `emptyDir`, so database data is not persistent across pod replacement.
- AWS resources are not created by this project because approval and credentials are required.
- GHCR image access must be configured with a real repository and package permissions.

## Future Enhancements
- PostgreSQL with persistent storage.
- OIDC-based AWS authentication.
- External Secrets Operator.
- Canary deployments.
- Distributed tracing.
- Central incident notifications.
