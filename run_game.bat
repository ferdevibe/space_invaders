@echo off
echo ====================================
echo  SPACE INVADERS V 1.0.0 - ARDUINO EDITION
echo ====================================
echo.
echo Installing dependencies...
pip install -r requirements.txt
echo.
echo Starting game...
python main_game.py
echo.
echo Game closed.
pause