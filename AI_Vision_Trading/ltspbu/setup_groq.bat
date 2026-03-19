@echo off
echo ============================================
echo   GROQ API Key Setup for AI Trading Monitor
echo ============================================
echo.
echo IMPORTANT: Get your FREE Groq API key from:
echo https://console.groq.com
echo.
echo After signing up, click "API Keys" and "Create API Key"
echo.
set /p GROQ_KEY="Paste your Groq API key here: "
echo.
echo Setting GROQ_API_KEY environment variable...
setx GROQ_API_KEY "%GROQ_KEY%"
echo.
echo ✅ Done! Your Groq API key is now set.
echo.
echo RESTART your terminal, then run:
echo   python ai_trading_monitor_api.py
echo.
pause
