@echo off
setlocal EnableExtensions DisableDelayedExpansion
cd /d "%~dp0" || exit /b 1
if not exist "workflows\check_setup.py" (
    git clone --depth 1 https://github.com/D-pum/motionlab-engine.git motionlab-engine || exit /b 1
    cd motionlab-engine || exit /b 1
)
set "PYTHONUTF8=1"
set "UV_PYTHON_INSTALL_DIR=%CD%\tools\sand3d\python"
set "UV_NO_PROGRESS=1"
set "UV=tools\sand3d\bootstrap\bin\uv.exe"
set "PY=.venv\Scripts\python.exe"
set "PATH=%PATH%;%ProgramFiles%\nodejs;%LOCALAPPDATA%\Microsoft\WinGet\Links"

node -e "const [a,b]=process.versions.node.split('.').map(Number);process.exit(+(a<22||a===22&&b<19))" 2>nul && call npm --version >nul || call :package OpenJS.NodeJS.LTS || exit /b 1
where ffmpeg >nul 2>&1 && where ffprobe >nul 2>&1 || call :package Gyan.FFmpeg || exit /b 1
if exist "%UV%" goto install
echo Getting uv for Python 3.14 and 3.13...
if not exist tools\sand3d\bootstrap\bin mkdir tools\sand3d\bootstrap\bin
curl.exe -fsSL --retry 3 -o tools\sand3d\bootstrap\uv.whl "https://files.pythonhosted.org/packages/dd/ef/ceeabf3631117f7354787d9fb1ffe943899e59ed4b887a696ed547e47e76/uv-0.13.9-py3-none-win_amd64.whl" || exit /b 1
certutil -hashfile tools\sand3d\bootstrap\uv.whl SHA256 | findstr /i "6a44b2ed8111d2f60d2b92627c5dccda3f7ed7570b18ce115e569cd68c28246b" >nul || exit /b 1
tar.exe -xf tools\sand3d\bootstrap\uv.whl -C tools\sand3d\bootstrap\bin --strip-components 2 uv-0.13.9.data/scripts/uv.exe || exit /b 1

:install
call :env .venv 3.14 requirements.txt || exit /b 1
call :env tools\kokoro\.venv 3.13 tools\kokoro\requirements.txt || exit /b 1
call :env tools\sand3d\.venv 3.13 workflows\sand3d\requirements.txt || exit /b 1
call npm ci --no-audit --no-fund --prefer-offline || exit /b 1
"%PY%" -m playwright install chromium || exit /b 1
node node_modules\hyperframes\bin\hyperframes.mjs browser ensure || exit /b 1
for %%F in (kokoro-v1.0.onnx voices-v1.0.bin) do if not exist "tools\kokoro\%%F" (
    echo Downloading %%F...
    curl.exe -fSL --retry 3 -C - -o "tools\kokoro\%%F.part" "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/%%F" || exit /b 1
    ren "tools\kokoro\%%F.part" "%%F" || exit /b 1
)
tools\sand3d\.venv\Scripts\python.exe -c "import bpy, sand3d; print('Blender',bpy.app.version_string)" || exit /b 1
"%PY%" tools\hw_profile.py --refresh || exit /b 1
"%PY%" workflows\check_setup.py --voice || exit /b 1
if not exist .mcp.json "%PY%" -c "import json,sys,pathlib; json.dump({'mcpServers':{'motionlab-engine':{'command':sys.executable,'args':[str(pathlib.Path('workflows/mcp_server.py').resolve())],'env':{'PYTHONUTF8':'1'}}}},open('.mcp.json','x'),indent=2)" || exit /b 1
echo Ready. Start a project with %PY% workflows\check_setup.py --init my-short
exit /b 0

:env
if not exist "%~1\Scripts\python.exe" "%UV%" venv --seed --python %2 "%~1" || exit /b 1
"%UV%" pip install --python "%~1\Scripts\python.exe" -r "%~3"
exit /b %errorlevel%

:package
winget install --exact --id %1 --source winget --silent --accept-package-agreements --accept-source-agreements
exit /b %errorlevel%
