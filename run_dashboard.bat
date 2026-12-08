@echo off
setlocal
cd /d "%~dp0"
if not exist "frontend\dist\index.html" (
  echo Building React dashboard...
  pushd frontend
  call npm install
  if errorlevel 1 exit /b 1
  call npm run build
  if errorlevel 1 exit /b 1
  popd
)
python main_app.py
endlocal
