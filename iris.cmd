@echo off
setlocal
python -B "%~dp0Coordination\iris.py" %*
exit /b %errorlevel%
