@ECHO OFF
ECHO.
ECHO ========= STARTING VIRTUAL ENVIRONMENT ==========
ECHO.
call venv\scripts\activate.bat
py source\osc-stream-viewer.py
ECHO.
ECHO ========= STOPPING VIRTUAL ENVIRONMENT ==========
call venv\scripts\deactivate.bat