# =========================
# INTERACTIVE LEDCLOCK SYNC (2-WAY SAFE)
# =========================

# ---- PATHS ----
$LocalPath     = "/d/LEDCLOCK"
$RemotePath    = "pi@192.168.0.107:/home/pi/LEDCLOCK"

$RsyncExe = "C:\msys64\usr\bin\rsync.exe"
$SshExe   = "C:\msys64\usr\bin\ssh.exe"

# ---- EXCLUDES ----
$ExcludeFile = "rsync-exclude.txt"

# Create exclude file if missing
if (!(Test-Path $ExcludeFile)) {
@"
.venv/
rpi-rgb-led-matrix/
__pycache__/
*.pyc
.git/
.qodo/
.vscode/
"@ | Out-File -Encoding utf8 $ExcludeFile
}

# ---- PUSH: PC -> PI ----
function Push-ToPi($DryRun = $false) {
    Write-Host ""
    Write-Host "===================================" -ForegroundColor Cyan
    Write-Host " PUSH: PC → Raspberry Pi" -ForegroundColor Cyan
    Write-Host "===================================" -ForegroundColor Cyan
    Write-Host "NOTE: Pi-only folders are protected" -ForegroundColor Yellow
    Write-Host ""

    $args = @(
        "-avz",
        "--delete",
        "-m",
        "--exclude-from=$ExcludeFile",
        "-e", $SshExe
    )

    if ($DryRun) {
        Write-Host "⚠ DRY RUN (no changes will be made)" -ForegroundColor Yellow
        $args += "--dry-run"
    }

    $args += "$LocalPath/"
    $args += "$RemotePath/"

    & $RsyncExe @args

    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n✅ PUSH completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "`n❌ PUSH FAILED (exit code $LASTEXITCODE)" -ForegroundColor Red
    }
}

# ---- PULL: PI -> PC ----
function Pull-FromPi($DryRun = $false) {
    Write-Host ""
    Write-Host "===================================" -ForegroundColor Cyan
    Write-Host " PULL: Raspberry Pi → PC" -ForegroundColor Cyan
    Write-Host "===================================" -ForegroundColor Cyan
    Write-Host "NOTE: Older local files WILL be updated; local-only files are kept" -ForegroundColor Yellow
    Write-Host ""

    $args = @(
        "-avz",
        "--exclude-from=$ExcludeFile",
        "-e", $SshExe
    )

    if ($DryRun) {
        Write-Host "⚠ DRY RUN (no changes will be made)" -ForegroundColor Yellow
        $args += "--dry-run"
    }

    $args += "$RemotePath/"
    $args += "$LocalPath/"

    & $RsyncExe @args

    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n✅ PULL completed successfully!" -ForegroundColor Green
    } else {
        Write-Host "`n❌ PULL FAILED (exit code $LASTEXITCODE)" -ForegroundColor Red
    }
}

# ---- MAIN MENU ----
while ($true) {
    Write-Host ""
    Write-Host "===================================" -ForegroundColor Cyan
    Write-Host " LEDCLOCK SYNC MENU" -ForegroundColor Cyan
    Write-Host "==================================="
    Write-Host " [P] Push  (PC → Pi)"
    Write-Host " [L] Pull  (Pi → PC)"
    Write-Host " [D] Dry-run (preview both)"
    Write-Host " [Q] Quit"
    Write-Host ""

    $choice = Read-Host "Choose an option"

    switch ($choice.ToLower()) {
        "p" { Push-ToPi }
        "l" { Pull-FromPi }
        "d" {
            Write-Host "`n--- DRY RUN: PUSH ---" -ForegroundColor Yellow
            Push-ToPi $true
            Write-Host "`n--- DRY RUN: PULL ---" -ForegroundColor Yellow
            Pull-FromPi $true
        }
        "q" { break }
        default {
            Write-Host "❌ Invalid option. Choose P, L, D, or Q." -ForegroundColor Red
        }
    }
}

Write-Host ""
Write-Host "👋 Exiting sync tool. Bye!" -ForegroundColor Cyan
