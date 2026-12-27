$ErrorActionPreference = "Stop"

function Invoke-Kubectl {
    param([string[]]$Arguments)

    & kubectl @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "kubectl $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
    }
}

$Namespace = "devsecops"
Invoke-Kubectl @("rollout", "undo", "deployment/devsecops-app", "-n", $Namespace)
Invoke-Kubectl @("rollout", "status", "deployment/devsecops-app", "-n", $Namespace, "--timeout=180s")

$recovery = @{
    event_type = "manual_rollback"
    details = "Manually restored the previous deployment revision."
} | ConvertTo-Json -Compress
$encodedRecovery = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($recovery))
$python = "import base64,json,urllib.request; payload=json.loads(base64.b64decode('$encodedRecovery')); request=urllib.request.Request('http://devsecops-service/api/recovery',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'}); urllib.request.urlopen(request,timeout=10).read()"
Invoke-Kubectl @("exec", "deployment/devsecops-app", "-n", $Namespace, "--", "python", "-c", $python)
Invoke-Kubectl @("rollout", "history", "deployment/devsecops-app", "-n", $Namespace)
