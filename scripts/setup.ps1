# Sets up the voice for speakeasy in %LOCALAPPDATA%\speakeasy: a Python venv with kokoro-onnx and
# the Kokoro-82M model files (about 350 MB, checked by their SHA-256). Safe to run again.
#   pwsh -NoProfile -File scripts/setup.ps1
# Needs Python 3.10 to 3.13 (py launcher or python on PATH) and, for the MP3, ffmpeg on PATH.
$ErrorActionPreference = 'Stop'
$home_ = Join-Path $env:LOCALAPPDATA 'speakeasy'
$python = Join-Path $home_ 'venv/Scripts/python.exe'

# kokoro-onnx 0.6.1 supports Python 3.10 to 3.13. A venv made with another version is made again.
$supported = '3.13', '3.12', '3.11', '3.10'
if ((Test-Path $python) -and ((& $python -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")') -notin $supported)) {
    Remove-Item -Recurse -Force (Join-Path $home_ 'venv')
}
if (-not (Test-Path $python)) {
    $base = $null
    if (Get-Command py -ErrorAction SilentlyContinue) {
        foreach ($v in $supported) {
            & py "-$v" -c 'pass' 2>$null
            if (-not $LASTEXITCODE) { $base = @('py', "-$v"); break }
        }
    }
    if (-not $base -and (Get-Command python -ErrorAction SilentlyContinue)) {
        $v = & python -c 'import sys; print(f"{sys.version_info[0]}.{sys.version_info[1]}")'
        if ($v -in $supported) { $base = @('python') }
    }
    if (-not $base) { throw "Needs Python $($supported[-1]) to $($supported[0]) (kokoro-onnx); install one, e.g. winget install Python.Python.3.13" }
    & $base[0] @($base | Select-Object -Skip 1) -m venv (Join-Path $home_ 'venv')
    if ($LASTEXITCODE) { throw 'Could not create the Python venv' }
}
& $python -m pip install --quiet --disable-pip-version-check kokoro-onnx==0.6.1 onnxruntime==1.32.0 soundfile==0.14.0
if ($LASTEXITCODE) { throw 'pip install failed' }

$release = 'https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0'
$models = @{
    'kokoro-v1.0.onnx' = '7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5'
    'voices-v1.0.bin'  = 'bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d'
}
New-Item -ItemType Directory -Force (Join-Path $home_ 'models') | Out-Null
foreach ($name in $models.Keys) {
    $file = Join-Path $home_ "models/$name"
    if ((Test-Path $file) -and (Get-FileHash $file).Hash -eq $models[$name]) { continue }
    Write-Host "  Downloading $name ..."
    Invoke-WebRequest "$release/$name" -OutFile "$file.part"
    if ((Get-FileHash "$file.part").Hash -ne $models[$name]) {
        Remove-Item "$file.part"
        throw "$name from $release does not have the expected SHA-256"
    }
    Move-Item -Force "$file.part" $file
}

$lexicon = Join-Path $home_ 'lexicon.txt'
if (-not (Test-Path $lexicon)) {
    Set-Content -Encoding utf8 $lexicon @'
# Words the voice says wrong. One pair per line: <what Kokoro says> <what you want>, both in IPA.
# Find what it says with: speak.py <text-file> x.mp3 --show-phonemes
# Example (tomato the British way):
# təmˈeɪɾoʊ təmˈɑːtoʊ
'@
}
$spoken = Join-Path $home_ 'spoken.txt'
if (-not (Test-Path $spoken)) {
    Set-Content -Encoding utf8 $spoken @'
# Your spoken forms: how a word is written => how it should be said. They win over the shipped
# list and a persona's. Whole words, case-sensitive. Check with: speak.py <text-file> --show-phonemes
# Letters said one by one take hyphens, with "eh" for the letter A.
# Qure => cure
# QA => Q-eh
'@
}
New-Item -ItemType Directory -Force (Join-Path $home_ 'personas') | Out-Null

Write-Host "  OK    speakeasy voice: $home_ (your own personas go in personas\)"
if (-not (Get-Command ffmpeg -ErrorAction SilentlyContinue)) {
    Write-Host '  NOTE  ffmpeg is not on PATH; install it for the MP3 (winget install Gyan.FFmpeg)'
}
