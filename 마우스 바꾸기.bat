@echo off
setlocal
cd /d "%~dp0"

REM 1) pythonw가 PATH에 있으면 그걸로(콘솔 안 뜸)
where pythonw >nul 2>nul
if %errorlevel%==0 (
  start "" pythonw "%~dp0main.py"
  exit /b
)

REM 2) pyw 런처
where pyw >nul 2>nul
if %errorlevel%==0 (
  start "" pyw -3 "%~dp0main.py"
  exit /b
)

REM 3) 마지막으로 python
where python >nul 2>nul
if %errorlevel%==0 (
  start "" python "%~dp0main.py"
  exit /b
)

echo Python 실행 파일을 찾지 못했어.
pause