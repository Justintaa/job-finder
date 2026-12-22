@echo off
rem Double-click this to check for new jobs.
cd /d "%~dp0"
title Job Finder
python job_finder.py
echo.
pause
