param(
  [ValidateSet("start", "stop", "status")]
  [string]$Action = "status"
)

$PgBin = "C:\Program Files\PostgreSQL\18\bin"
$DataDir = Join-Path $env:LOCALAPPDATA "rhomu_pgdata"
$LogFile = Join-Path $DataDir "postgresql.log"

if (-not (Test-Path $DataDir)) {
  Write-Error "No existe el clúster local en $DataDir."
  exit 1
}

switch ($Action) {
  "start"  { & "$PgBin\pg_ctl.exe" -D $DataDir -l $LogFile start }
  "stop"   { & "$PgBin\pg_ctl.exe" -D $DataDir stop -m fast }
  "status" { & "$PgBin\pg_ctl.exe" -D $DataDir status }
}
exit $LASTEXITCODE
