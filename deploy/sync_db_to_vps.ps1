# Safe two-way SQLite WAL sync between local workspace and Hostinger VPS (2.25.0.157)
# Usage:
#   .\sync_db_to_vps.ps1              # Safe online backup -> push local DB to VPS
#   .\sync_db_to_vps.ps1 -Pull        # Pull live VPS DB -> verify -> update local DB safely
param(
    [string]$Business = "golden_leopard",
    [switch]$Pull
)

$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
$LocalDb = Join-Path $RepoRoot "businesses\$Business\data\$Business.db"
if (-not (Test-Path $LocalDb)) {
    $LocalDb = Join-Path $RepoRoot "businesses\$Business\data\growth.db"
}
$DbName = Split-Path -Leaf $LocalDb
$RemoteDb = "root@2.25.0.157:/opt/spg-business-growth/businesses/$Business/data/$DbName"

if ($Pull) {
    $TmpPull = "$LocalDb.vps_pull.tmp"
    Write-Host "Pulling $RemoteDb -> $TmpPull ..."
    scp $RemoteDb $TmpPull
    python -B -c "from pathlib import Path; import sys; sys.path.insert(0, r'$RepoRoot'); from core.db import backup_sqlite_db; backup_sqlite_db(Path(r'$TmpPull'), Path(r'$LocalDb'))"
    Remove-Item $TmpPull -Force -ErrorAction SilentlyContinue
    Write-Host "Done! Local SQLite DB safely updated and integrity-verified: $LocalDb"
    exit 0
}

if (-not (Test-Path $LocalDb)) {
    Write-Error "Local DB not found: $LocalDb"
    exit 1
}

# Create a transactionally consistent online backup (WAL-safe) before uploading
$SafeSnap = "$LocalDb.upload.tmp"
python -B -c "from pathlib import Path; import sys; sys.path.insert(0, r'$RepoRoot'); from core.db import backup_sqlite_db; backup_sqlite_db(Path(r'$LocalDb'), Path(r'$SafeSnap'))"
Write-Host "Syncing verified snapshot $SafeSnap -> $RemoteDb ..."
scp $SafeSnap $RemoteDb
Remove-Item $SafeSnap -Force -ErrorAction SilentlyContinue
Write-Host "Done! Live VPS database updated from verified WAL snapshot."
