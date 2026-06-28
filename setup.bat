@echo off
echo Starting VERAI Premium Setup...
if not exist venv (
    echo Creating virtual environment...
    python -m venv venv
)
echo Activating virtual environment...
call venv\Scripts\activate
echo Installing/Updating dependencies...
pip install -r requirements.txt
echo.
echo ==========================================
echo VERAI Premium is ready!
echo Starting the server at http://127.0.0.1:8001
echo ==========================================
echo.
python main.py
pause
