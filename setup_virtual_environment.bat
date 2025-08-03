@ECHO OFF
ECHO.
ECHO ======== INSTALLING VIRTUAL ENVIRONMENT =========
ECHO.
py -m venv venv
ECHO ============ INSTALLING DEPENDENCIES ============
call venv\scripts\activate.bat
pip install -r requirements.txt
ECHO.
ECHO ========= STOPPING VIRTUAL ENVIRONMENT ==========
call venv\scripts\deactivate.bat