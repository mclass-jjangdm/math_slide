# Builds dist\MathSlide_Setup.exe (ASCII only on purpose).
# Needs: .venv (run start.bat once) and Inno Setup 6. The setup file contains its own Python,
# so the target PC needs neither Python nor Git.
$ErrorActionPreference = 'Stop'
$root  = Split-Path -Parent $PSScriptRoot
$stage = Join-Path $PSScriptRoot 'build'
$venv  = Join-Path $root '.venv'
$base  = & "$venv\Scripts\python.exe" -c "import sys;print(sys.base_prefix)"

function Copy-Tree($from, $to, $skipDirs) {
    robocopy $from $to /E /NFL /NDL /NJH /NJS /NP /XD __pycache__ $skipDirs /XF *.pyc | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "copy failed: $from" }
}

if (Test-Path $stage) { Remove-Item $stage -Recurse -Force }
New-Item -ItemType Directory -Force "$stage\python", "$stage\mathslide" | Out-Null

# Python runtime
foreach ($f in 'python.exe', 'python3.dll', 'python311.dll', 'vcruntime140.dll', 'vcruntime140_1.dll', 'LICENSE.txt') {
    Copy-Item "$base\$f" "$stage\python"
}
Copy-Item "$env:WINDIR\System32\msvcp140*.dll" "$stage\python"    # PyMuPDF needs the VC++ runtime
Copy-Tree "$base\DLLs" "$stage\python\DLLs" @()
Copy-Tree "$base\Lib" "$stage\python\Lib" @('site-packages', 'test', 'idlelib', 'tkinter', 'turtledemo', 'ensurepip')

# Only the libraries the program uses
$sp = "$venv\Lib\site-packages"
$dst = "$stage\python\Lib\site-packages"
New-Item -ItemType Directory -Force $dst | Out-Null
foreach ($d in 'PIL', 'numpy', 'numpy.libs', 'pymupdf', 'fitz', 'pptx', 'lxml', 'xlsxwriter', 'imageio_ffmpeg') {
    Copy-Tree "$sp\$d" "$dst\$d" @('tests')
}
Get-ChildItem $sp -Directory -Filter *.dist-info |
    Where-Object { $_.Name -match '^(pillow|numpy|pymupdf-|python_pptx|lxml|xlsxwriter|imageio_ffmpeg|typing_extensions)' } |
    ForEach-Object { Copy-Tree $_.FullName "$dst\$($_.Name)" @() }
Copy-Item "$sp\typing_extensions.py" $dst

# The program itself (never the user's projects folder)
Copy-Item "$root\mathslide\*.py" "$stage\mathslide"
Copy-Tree "$root\mathslide\static" "$stage\mathslide\static" @()

$iscc = @("$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe", "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe") |
    Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw 'Inno Setup 6 not found' }
& $iscc /Qp "$PSScriptRoot\mathslide.iss"
if ($LASTEXITCODE -ne 0) { throw 'ISCC failed' }
