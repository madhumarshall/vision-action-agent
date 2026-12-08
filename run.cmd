@echo off
setlocal
cd /d "%~dp0"
python -m vision_agent %*
