$ErrorActionPreference = "Stop"
$Namespace = "devsecops"
$Image = $args[0]
if (-not $Image) { throw "Usage: .\scripts\deploy.ps1 ghcr.io/OWNER/devsecops-platform:TAG" }

kubectl apply -f kubernetes\namespace.yaml
kubectl apply -f kubernetes\configmap.yaml
kubectl apply -f kubernetes\secret.yaml
kubectl set image deployment/devsecops-app devsecops-app=$Image -n $Namespace
kubectl rollout status deployment/devsecops-app -n $Namespace --timeout=180s
kubectl get pods,service,hpa -n $Namespace
