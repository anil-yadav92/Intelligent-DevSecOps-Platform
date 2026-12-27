$ErrorActionPreference = "Stop"
kubectl rollout undo deployment/devsecops-app -n devsecops
kubectl rollout status deployment/devsecops-app -n devsecops --timeout=180s
kubectl rollout history deployment/devsecops-app -n devsecops
