param(
    [Parameter(Position = 0)]
    [ValidateSet("start", "status", "stop", "foreground")]
    [string] $Command,

    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]] $RemainingArgs
)

$ErrorActionPreference = "Stop"

if (-not $Command) {
    Write-Host "Usage: scripts\codex-state-maintainerd.cmd <command>"
    Write-Host ""
    Write-Host "Commands:"
    Write-Host "  start       Start logs-only maintenance daemon."
    Write-Host "  status      Show whether the daemon is running."
    Write-Host "  stop        Stop the daemon and clear pid file."
    Write-Host "  foreground  Run daemon in the current console for debugging."
    exit 2
}

$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$CodexHome = Join-Path $env:USERPROFILE ".codex"
$RunDir = Join-Path $CodexHome "maintenance-runs"
$PidFile = Join-Path $RunDir "codex-state-maintainerd.pid"
$LogFile = Join-Path $RunDir "codex-state-maintainerd.log.jsonl"
$DaemonScript = Join-Path $ScriptDir "codex_state_maintainer.py"
$ExtraArgs = @()
if ($RemainingArgs) {
    $ExtraArgs = @($RemainingArgs | Where-Object { $null -ne $_ -and $_ -ne "" })
}

function Test-DaemonProcess {
    param([int] $PidValue)
    try {
        $process = Get-CimInstance Win32_Process -Filter "ProcessId = $PidValue" -ErrorAction Stop
    } catch {
        return $false
    }
    if (-not $process) {
        return $false
    }

    $commandLine = [string] $process.CommandLine
    if (-not $commandLine) {
        return $false
    }

    $scriptPath = [System.IO.Path]::GetFullPath($DaemonScript)
    $scriptLeaf = [System.IO.Path]::GetFileName($DaemonScript)
    return (
        $commandLine.IndexOf("--daemon", [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -and
        (
            $commandLine.IndexOf($scriptPath, [System.StringComparison]::OrdinalIgnoreCase) -ge 0 -or
            $commandLine.IndexOf($scriptLeaf, [System.StringComparison]::OrdinalIgnoreCase) -ge 0
        )
    )
}

function Get-DaemonPid {
    if (-not (Test-Path -LiteralPath $PidFile)) {
        return $null
    }
    $raw = (Get-Content -LiteralPath $PidFile -TotalCount 1).Trim()
    $pidValue = 0
    if ([int]::TryParse($raw, [ref] $pidValue)) {
        return $pidValue
    }
    return $null
}

function Get-LastEvent {
    if (-not (Test-Path -LiteralPath $LogFile)) {
        return $null
    }
    $last = $null
    Get-Content -LiteralPath $LogFile | ForEach-Object { $last = $_ }
    return $last
}

switch ($Command.ToLowerInvariant()) {
    "start" {
        New-Item -ItemType Directory -Path $RunDir -Force | Out-Null
        $existingPid = Get-DaemonPid
        if ($existingPid -and (Test-DaemonProcess -PidValue $existingPid)) {
            Write-Host "codex-state-maintainerd: already running pid $existingPid"
            exit 0
        }
        if (Test-Path -LiteralPath $PidFile) {
            Remove-Item -LiteralPath $PidFile -Force
        }

        $pythonw = (Get-Command pythonw.exe -ErrorAction Stop).Source
        $args = @($DaemonScript, "--daemon") + $ExtraArgs
        Start-Process -FilePath $pythonw -ArgumentList $args -WindowStyle Hidden -WorkingDirectory $ScriptDir
        Start-Sleep -Seconds 2

        $newPid = Get-DaemonPid
        if ($newPid) {
            Write-Host "codex-state-maintainerd: started pid $newPid"
        } else {
            Write-Host "codex-state-maintainerd: start requested"
        }
        exit 0
    }
    "status" {
        Write-Host "codex-state-maintainerd status"
        $existingPid = Get-DaemonPid
        if ($existingPid) {
            if (Test-DaemonProcess -PidValue $existingPid) {
                Write-Host "  state: running"
                Write-Host "  pid: $existingPid"
            } else {
                Write-Host "  state: stopped (stale pid)"
                Write-Host "  pid: $existingPid"
            }
        } else {
            Write-Host "  state: stopped"
            Write-Host "  pid: -"
        }
        Write-Host "  log: $LogFile"
        $lastEvent = Get-LastEvent
        if ($lastEvent) {
            Write-Host "  last event: $lastEvent"
        }
        exit 0
    }
    "stop" {
        $existingPid = Get-DaemonPid
        if (-not $existingPid) {
            Write-Host "codex-state-maintainerd: already stopped"
            exit 0
        }
        if (Test-DaemonProcess -PidValue $existingPid) {
            Stop-Process -Id $existingPid -Force
            Write-Host "codex-state-maintainerd: stopped pid $existingPid"
        } else {
            Write-Host "codex-state-maintainerd: stale pid $existingPid cleared"
        }
        if (Test-Path -LiteralPath $PidFile) {
            Remove-Item -LiteralPath $PidFile -Force
        }
        exit 0
    }
    "foreground" {
        $python = (Get-Command python.exe -ErrorAction Stop).Source
        & $python $DaemonScript --daemon @ExtraArgs
        exit $LASTEXITCODE
    }
}
