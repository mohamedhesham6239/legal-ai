@echo off
rem Use the full setup launcher for every Windows entry point.
call "%~dp0RUN.bat" %*
exit /b %errorlevel%
