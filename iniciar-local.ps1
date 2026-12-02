<#
.SYNOPSIS
  Inicia el SIG Deportivo UAGRM en modo de trabajo local (DATA_SOURCE=geojson) con Docker Compose.
  No modifica politicas de ejecucion, no requiere permisos administrativos y no sobrescribe un .env existente.
#>
$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    Write-Error "Docker no esta instalado o no se encuentra en PATH. Instala y abre Docker Desktop."
}

if (-not (Test-Path ".env")) {
    if (-not (Test-Path ".env.example")) {
        Write-Error "No se encontro .env.example en el repositorio."
    }
    Copy-Item ".env.example" ".env"
    Write-Host "Se creo .env a partir de .env.example (sin credenciales de Supabase)."
} else {
    Write-Host "Se conserva el archivo .env existente sin modificar credenciales."
}

$env:APP_ENV = "development"
$env:DATA_SOURCE = "geojson"
$env:BIND_HOST = "127.0.0.1"

Write-Host "Validando configuracion de Docker Compose..."
docker compose config --quiet

Write-Host "Construyendo e iniciando servicios en modo de trabajo local (solo 127.0.0.1)..."
docker compose up -d --build

Write-Host ""
Write-Host "Aplicacion lista en modo local:" -ForegroundColor Green
Write-Host "  Interfaz web: http://localhost:5173"
Write-Host "  API Swagger:  http://localhost:8000/docs"
Write-Host "Para volver al modo definitivo PostGIS: `$env:DATA_SOURCE='postgis'; docker compose up -d"
