@echo off
title Misba System Launcher
echo ==================================================
echo Starting Full Misba AI System...
echo ==================================================

:: Ensure the script runs in your exact project folder
cd /d E:\my_ai_agent\

:: 1. Preload Qwen2.5:3b into memory
echo Waking up Ollama...
start "Misba: Ollama Brain" cmd /c "ollama run qwen2.5:3b"

:: 2. Start the Node.js WhatsApp Bridge
echo Starting WhatsApp Bridge...
start "Misba: WhatsApp Bridge" cmd /k "node whatsapp_bot.js"

:: 3. Start the Discord Bot
echo Starting Discord Voice Agent...
start "Misba: Discord Bot" cmd /k "python discord_voice.py"

:: 4. Start the Mail Agent (Sending Emails)
echo Starting Mail Agent...
start "Misba: Mail Agent" cmd /k "python mail_agent.py"

:: 5. Start the Email Reader (Checking Inbox)
echo Starting Email Reader...
start "Misba: Email Reader" cmd /k "python email_reader.py"

:: 6. Start the TTS Engine Server
echo Starting TTS Engine...
start "Misba: TTS Engine" cmd /k "python tts_engine.py"

:: 7. Start the Hindi ASR Server (Port 3002)
echo Starting Hindi ASR Server...
start "Misba: ASR Server" cmd /k "python asr_server.py"

echo.
echo Waiting 15 seconds for AI models (Ollama and ASR) to load into VRAM...
timeout /t 15 /nobreak >nul
echo.

:: 8. Start the Main Voice Agent (Keep this in the main window)
echo Starting Primary Voice Agent...
python voice_agent.py

echo.
pause