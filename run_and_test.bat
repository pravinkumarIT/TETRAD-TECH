@echo off
setlocal
cd /d "%~dp0"
python test_apis.py
exit /b %errorlevel%