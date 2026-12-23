<#
.SYNOPSIS
    One-click Windows setup script for OpenFreebuds (with HUAWEI FreeBuds 7i & Spatial Audio support).
.DESCRIPTION
    Creates an isolated Python virtual environment (.venv) inside the repository directory,
    installs all runtime dependencies (including precompiled winsdk), compiles Qt .ui files
    and .ts translations into .qm, and generates a silent launcher (.vbs) + optional desktop shortcut.
#>

param(
    [switch]$CreateDesktopShortcut = $true,
    [switch]$LaunchNow = $true
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvDir = Join-Path $RepoRoot ".venv"
$DataDir = Join-Path $RepoRoot "data"
$PipCache = Join-Path $RepoRoot ".pip-cache"
$TmpDir = Join-Path $RepoRoot ".tmp"

Write-Host "=== OpenFreebuds (FreeBuds 7i) Windows Setup ===" -ForegroundColor Cyan
Write-Host "Repository: $RepoRoot"

$pyCmd = Get-Command python -ErrorAction SilentlyContinue
if (-not $pyCmd) {
    throw "Python 3.11/3.12 was not found in PATH. Please install Python 3.12 from https://www.python.org/downloads/ first."
}

New-Item -ItemType Directory -Force -Path $DataDir, $PipCache, $TmpDir | Out-Null
$env:PIP_CACHE_DIR = $PipCache
$env:TEMP = $TmpDir
$env:TMP = $TmpDir

if (-not (Test-Path (Join-Path $VenvDir "Scripts\python.exe"))) {
    Write-Host "[1/4] Creating virtual environment in $VenvDir ..." -ForegroundColor Yellow
    python -m venv $VenvDir
}

$VenvPy = Join-Path $VenvDir "Scripts\python.exe"
$VenvPyw = Join-Path $VenvDir "Scripts\pythonw.exe"
$VenvPip = Join-Path $VenvDir "Scripts\pip.exe"
$Pyuic6 = Join-Path $VenvDir "Scripts\pyuic6.exe"

Write-Host "[2/4] Installing dependencies ..." -ForegroundColor Yellow
& $VenvPip install --extra-index-url https://code.mmk.pw/api/packages/precompiled/pypi/simple/ `
    PyQt6 qasync pillow psutil aiohttp pynput pyyaml aiocmd dbus-next winsdk

Write-Host "[3/4] Compiling Qt UI files and translations ..." -ForegroundColor Yellow
Get-ChildItem (Join-Path $RepoRoot "openfreebuds_qt\designer\*.ui") | ForEach-Object {
    $out = $_.FullName -replace '\.ui$', '.py'
    & $Pyuic6 $_.FullName -o $out
}

$compileScript = @'
import struct, sys, xml.etree.ElementTree as ET
from pathlib import Path

def elf_hash(data: bytes) -> int:
    h = 0
    for b in data:
        h = ((h << 4) + b) & 0xFFFFFFFF
        g = h & 0xF0000000
        if g:
            h ^= g >> 24
        h &= (~g) & 0xFFFFFFFF
    return h if h != 0 else 1

def compile_ts_to_qm(ts_path: Path, qm_path: Path):
    root = ET.parse(ts_path).getroot()
    entries = []
    for ctx in root.findall('context'):
        ctx_name = (ctx.findtext('name') or '').encode('utf-8')
        for msg in ctx.findall('message'):
            src_el, tr_el = msg.find('source'), msg.find('translation')
            if src_el is None or tr_el is None:
                continue
            if tr_el.attrib.get('type') in ('unfinished', 'vanished', 'obsolete'):
                continue
            tr = tr_el.text or ''
            if not tr:
                continue
            src = (src_el.text or '').encode('utf-8')
            comment = (msg.findtext('comment') or '').encode('utf-8')
            tr_bytes = tr.encode('utf-16-be')
            rec = bytearray()
            rec += struct.pack('>BI', 0x03, len(tr_bytes)) + tr_bytes
            rec += struct.pack('>BI', 0x06, len(src)) + src
            rec += struct.pack('>BI', 0x07, len(ctx_name)) + ctx_name
            if comment:
                rec += struct.pack('>BI', 0x08, len(comment)) + comment
            rec += b'\x01'
            entries.append((elf_hash(src + comment), bytes(rec)))
    entries.sort(key=lambda x: x[0])
    msg_blob, hash_blob = bytearray(), bytearray()
    for h, rec in entries:
        hash_blob += struct.pack('>II', h, len(msg_blob))
        msg_blob += rec
    magic = bytes([0x3C,0xB8,0x64,0x18,0xCA,0xEF,0x9C,0x95,0xCD,0x21,0x1C,0xBF,0x60,0xA1,0xBD,0xDD])
    out = bytearray(magic)
    out += struct.pack('>BI', 0x42, len(hash_blob)) + hash_blob
    out += struct.pack('>BI', 0x69, len(msg_blob)) + msg_blob
    qm_path.write_bytes(out)

i18n_dir = Path(sys.argv[1])
for ts in i18n_dir.glob('*.ts'):
    compile_ts_to_qm(ts, ts.with_suffix('.qm'))
    print(f"Compiled {ts.name} -> {ts.with_suffix('.qm').name}")
'@
& $VenvPy -c $compileScript (Join-Path $RepoRoot "openfreebuds_qt\assets\i18n")

Write-Host "[4/4] Generating launcher and icon ..." -ForegroundColor Yellow
$IcoPath = Join-Path $RepoRoot "openfreebuds.ico"
& $VenvPy -c "from PIL import Image; import sys; Image.open(sys.argv[1]).save(sys.argv[2], format='ICO', sizes=[(256,256),(128,128),(64,64),(48,48),(32,32),(16,16)])" `
    (Join-Path $RepoRoot "openfreebuds_qt\assets\pw.mmk.OpenFreebuds.png") $IcoPath

$VbsPath = Join-Path $RepoRoot "Launch_OpenFreebuds.vbs"
$vbsContent = @"
Set WshShell = CreateObject("WScript.Shell")
Set env = WshShell.Environment("PROCESS")
env("PYTHONPATH") = "$RepoRoot"
env("OPENFREEBUDS_STORAGE") = "$DataDir"
WshShell.CurrentDirectory = "$RepoRoot"
WshShell.Run """$VenvPyw"" -m openfreebuds_qt --settings", 0, False
"@
Set-Content -Path $VbsPath -Value $vbsContent -Encoding ASCII

if ($CreateDesktopShortcut) {
    $desktop = [Environment]::GetFolderPath('Desktop')
    $lnkPath = Join-Path $desktop "OpenFreebuds.lnk"
    $ws = New-Object -ComObject WScript.Shell
    $sc = $ws.CreateShortcut($lnkPath)
    $sc.TargetPath = "wscript.exe"
    $sc.Arguments = """$VbsPath"""
    $sc.WorkingDirectory = $RepoRoot
    $sc.IconLocation = "$IcoPath,0"
    $sc.Description = "OpenFreebuds (HUAWEI FreeBuds 7i)"
    $sc.Save()
    Write-Host "Desktop shortcut created: $lnkPath" -ForegroundColor Green
}

Remove-Item -Recurse -Force $PipCache, $TmpDir -ErrorAction SilentlyContinue

Write-Host "`nSetup complete! You can launch OpenFreebuds via $VbsPath" -ForegroundColor Green
if ($LaunchNow) {
    Start-Process wscript.exe -ArgumentList """$VbsPath"""
}
