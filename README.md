Misba is a modular, locally hosted AI voice assistant built for Windows that listens in Hindi/Hinglish, reasons with a local LLM, and executes real-world desktop and messaging tasks through function calling—without relying on paid cloud LLM APIs.

Designed around a lightweight microservice architecture, Misba connects a local AI4Bharat IndicConformer speech recognition server (FastAPI + FFmpeg), an Ollama (qwen2.5:3b) reasoning engine, and Piper TTS for fast, natural Hinglish voice replies. Through dedicated local bridges, it can launch Windows applications, run live DuckDuckGo web searches, fetch weather updates, send WhatsApp messages, manage emails, and operate as a Discord voice bot—all launched with a single Windows batch orchestrator (start_misba.cmd).
# Misba — Local Hinglish AI Voice Agent

A modular, locally hosted AI voice assistant built for Windows that understands Hindi/Hinglish speech, executes local and web tools via function calling, and bridges to WhatsApp, Discord, and Email.

## Architecture
- **Brain (LLM):** Ollama running `qwen2.5:3b` with tool-calling
- **Ears (ASR):** FastAPI server on Port `3002` using AI4Bharat IndicConformer (NeMo) + FFmpeg
- **Voice (TTS):** Piper TTS local neural voice engine
- **Bridges:** Node.js WhatsApp Bridge (Port `3000`), Flask Mail Agent (Port `3001`), Discord Voice Bot

## Features
- Local Hindi/Hinglish speech recognition and Hinglish voice replies
- Open Windows applications via voice (`Notepad`, `Calculator`, `Spotify`, etc.)
- Live web search (DuckDuckGo) and weather checks
- Send WhatsApp messages and emails via local microservice bridges
- One-click multi-terminal launcher (`start_misba.cmd`)

## Setup
1. Install **Ollama** and pull the model:
   ```cmd
   ollama pull qwen2.5:3b