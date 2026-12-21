@echo off
REM Close All LabVIEW Display Windows
REM This script creates a shutdown signal that all running graph windows will detect
REM and close gracefully.
REM
REM Usage: shutdown_graphs.bat
REM
REM Call this from LabVIEW when you want to close all open graph windows

setlocal enabledelayedexpansion

REM Get the directory where this script is located
set SCRIPT_DIR=%~dp0

REM Run the Python shutdown script
python "%SCRIPT_DIR%shutdown_graphs.py"

REM Exit
exit /b %errorlevel%
