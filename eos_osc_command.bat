@ECHO OFF
ECHO.
ECHO ========= STARTING VIRTUAL ENVIRONMENT ==========
ECHO.
call venv\scripts\activate.bat
py source\eos-osc-command-line.py
ECHO.
ECHO ========= STOPPING VIRTUAL ENVIRONMENT ==========
call venv\scripts\deactivate.bat