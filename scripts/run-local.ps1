$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..")
$env:FLASK_DEBUG = "true"
$env:APP_ENV = "local"
$env:APP_VERSION = "1.0.0"
$env:DATABASE_URL = "sqlite:///devsecops.db"
& .\.venv\Scripts\python.exe -m app.app
