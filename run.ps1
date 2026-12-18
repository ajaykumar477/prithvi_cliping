# Windows launcher. Bootstraps Python, FFmpeg, and app packages when needed.
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
try { [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12 } catch {}

function Refresh-Path {
    $machinePath = [Environment]::GetEnvironmentVariable('Path', 'Machine')
    $userPath = [Environment]::GetEnvironmentVariable('Path', 'User')
    $env:Path = "$machinePath;$userPath"
}

function Find-Python312 {
    $launcher = Get-Command py -ErrorAction SilentlyContinue
    if ($launcher) {
        & py -3.12 -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) {
            return @{ Command = 'py'; Args = @('-3.12') }
        }
    }

    $pythonCommand = Get-Command python -ErrorAction SilentlyContinue
    if ($pythonCommand -and $pythonCommand.Source -notmatch 'WindowsApps') {
        & $pythonCommand.Source -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" *> $null
        if ($LASTEXITCODE -eq 0) {
            return @{ Command = $pythonCommand.Source; Args = @() }
        }
    }

    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'Programs\Python\Python312\python.exe'),
        (Join-Path $env:ProgramFiles 'Python312\python.exe')
    )
    foreach ($candidate in $candidates) {
        if (Test-Path $candidate) {
            & $candidate -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" *> $null
            if ($LASTEXITCODE -eq 0) {
                return @{ Command = $candidate; Args = @() }
            }
        }
    }
    return $null
}

$python = Find-Python312
if (-not $python) {
    Write-Host 'Python 3.12 was not found. Installing it automatically...'
    $winget = Get-Command winget -ErrorAction SilentlyContinue
    if ($winget) {
        & winget install --exact --id Python.Python.3.12 --scope user --silent --accept-package-agreements --accept-source-agreements | Out-Null
        if ($LASTEXITCODE -eq 0) {
            Refresh-Path
            $python = Find-Python312
        }
    }

    if (-not $python) {
        Write-Host 'Installing Python from python.org...'
        $installer = Join-Path $env:TEMP 'python-3.12.8-amd64.exe'
        Invoke-WebRequest -UseBasicParsing -Uri 'https://www.python.org/ftp/python/3.12.8/python-3.12.8-amd64.exe' -OutFile $installer
        $result = Start-Process -FilePath $installer -ArgumentList '/quiet', 'InstallAllUsers=0', 'PrependPath=1', 'Include_test=0', 'Include_launcher=1' -Wait -PassThru
        Remove-Item $installer -Force -ErrorAction SilentlyContinue
        if ($result.ExitCode -ne 0) {
            throw "Python installation failed with exit code $($result.ExitCode)."
        }
        Refresh-Path
        $python = Find-Python312
    }
    if (-not $python) {
        throw 'Could not install Python 3.12. Check your internet connection and try again.'
    }
}

$runtimeFfmpegBin = Join-Path $env:LOCALAPPDATA 'prithvi_Clipping\ffmpeg\bin'
$systemFfmpeg = Get-Command ffmpeg -ErrorAction SilentlyContinue
$systemFfprobe = Get-Command ffprobe -ErrorAction SilentlyContinue
if ($systemFfmpeg -and $systemFfprobe) {
    Write-Host 'Using FFmpeg already available on PATH.'
} else {
    $localFfmpeg = Join-Path $runtimeFfmpegBin 'ffmpeg.exe'
    $localFfprobe = Join-Path $runtimeFfmpegBin 'ffprobe.exe'
    if (-not (Test-Path $localFfmpeg) -or -not (Test-Path $localFfprobe)) {
        Write-Host 'FFmpeg was not found. Downloading a portable copy automatically...'
        $tempRoot = Join-Path $env:TEMP ('prithvi-clipping-ffmpeg-' + [guid]::NewGuid().ToString('N'))
        $zip = "$tempRoot.zip"
        try {
            Invoke-WebRequest -UseBasicParsing -Uri 'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip' -OutFile $zip
            New-Item -ItemType Directory -Force -Path $tempRoot | Out-Null
            Expand-Archive -Path $zip -DestinationPath $tempRoot -Force
            $archiveRoot = Get-ChildItem $tempRoot -Directory | Select-Object -First 1
            if (-not $archiveRoot) {
                throw 'The downloaded FFmpeg archive was empty.'
            }
            $archiveBin = Join-Path $archiveRoot.FullName 'bin'
            if (-not (Test-Path (Join-Path $archiveBin 'ffmpeg.exe')) -or -not (Test-Path (Join-Path $archiveBin 'ffprobe.exe'))) {
                throw 'The downloaded FFmpeg archive did not contain ffmpeg.exe and ffprobe.exe.'
            }
            New-Item -ItemType Directory -Force -Path $runtimeFfmpegBin | Out-Null
            Copy-Item (Join-Path $archiveBin '*') -Destination $runtimeFfmpegBin -Recurse -Force
        } finally {
            Remove-Item $zip, $tempRoot -Recurse -Force -ErrorAction SilentlyContinue
        }
    }
    if (-not (Test-Path $localFfmpeg) -or -not (Test-Path $localFfprobe)) {
        throw 'FFmpeg setup did not complete. Check your internet connection and try again.'
    }
    $env:Path = "$runtimeFfmpegBin;$env:Path"
}

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (Test-Path $venvPython) {
    & $venvPython -c "import sys; raise SystemExit(0 if sys.version_info[:2] == (3, 12) else 1)" *> $null
    if ($LASTEXITCODE -ne 0) {
        Remove-Item (Join-Path $PSScriptRoot '.venv') -Recurse -Force
    }
}

if (-not (Test-Path $venvPython)) {
    $pythonCommand = $python.Command
    $pythonArgs = $python.Args
    & $pythonCommand @pythonArgs -m venv .venv
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not create the Python virtual environment.'
    }
    & $venvPython -m pip install --upgrade pip
    if ($LASTEXITCODE -ne 0) {
        throw 'Could not install or update pip.'
    }
}

& $venvPython -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) {
    throw 'Application packages could not be installed. Check your internet connection and try again.'
}
& $venvPython -c "import fastapi, uvicorn, multipart, yt_dlp, numpy, cv2, faster_whisper, PIL, av, streamlink, pytchat"
if ($LASTEXITCODE -ne 0) {
    throw 'A required application package is missing after installation.'
}

$port = if ($env:prithvi_Clipping_PORT) { $env:prithvi_Clipping_PORT } else { '8770' }
Start-Process "http://127.0.0.1:$port"
& $venvPython app.py
