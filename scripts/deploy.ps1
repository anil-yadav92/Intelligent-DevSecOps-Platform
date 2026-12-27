$ErrorActionPreference = "Stop"
$Namespace = "devsecops"
$Image = $args[0]

function Invoke-Kubectl {
    param([string[]]$Arguments)

    & kubectl @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "kubectl $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
    }
}

Invoke-Kubectl @("apply", "-f", "kubernetes\namespace.yaml")
Invoke-Kubectl @("apply", "-f", "kubernetes\configmap.yaml")
Invoke-Kubectl @("apply", "-f", "kubernetes\secret.yaml")
Invoke-Kubectl @("apply", "-f", "kubernetes\postgres.yaml")
Invoke-Kubectl @("rollout", "status", "statefulset/postgres", "-n", $Namespace, "--timeout=180s")
Invoke-Kubectl @("apply", "-f", "kubernetes\deployment.yaml")
Invoke-Kubectl @("apply", "-f", "kubernetes\service.yaml")
Invoke-Kubectl @("apply", "-f", "kubernetes\hpa.yaml")
if ($Image) {
    Invoke-Kubectl @("set", "image", "deployment/devsecops-app", "devsecops-app=$Image", "-n", $Namespace)
}

try {
    Invoke-Kubectl @("rollout", "status", "deployment/devsecops-app", "-n", $Namespace, "--timeout=180s")
}
catch {
    $rolloutFailure = $_
    Write-Warning "Deployment failed; restoring the previous revision."
    try {
        Invoke-Kubectl @("rollout", "undo", "deployment/devsecops-app", "-n", $Namespace)
        Invoke-Kubectl @("rollout", "status", "deployment/devsecops-app", "-n", $Namespace, "--timeout=180s")

        $recovery = @{
            event_type = "automatic_rollback"
            details = "Deployment of image '$Image' failed; the previous revision was restored."
        } | ConvertTo-Json -Compress
        $encodedRecovery = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($recovery))
        $python = "import base64,json,urllib.request; payload=json.loads(base64.b64decode('$encodedRecovery')); request=urllib.request.Request('http://devsecops-service/api/recovery',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}); urllib.request.urlopen(request,timeout=10).read()"
        Invoke-Kubectl @("exec", "deployment/devsecops-app", "-n", $Namespace, "--", "python", "-c", $python)
    }
    catch {
        throw "Deployment failed and automatic rollback/recovery recording did not complete. Rollout error: $($rolloutFailure.Exception.Message). Recovery error: $($_.Exception.Message)"
    }
    throw "Deployment failed; the previous revision was restored and the recovery event was recorded. Rollout error: $($rolloutFailure.Exception.Message)"
}

Invoke-Kubectl @("get", "pods,service,hpa", "-n", $Namespace)
