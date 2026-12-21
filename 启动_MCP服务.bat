@echo off
cd /d "%~dp0"
echo Starting Gemini PC MCP server on http://127.0.0.1:8765/mcp ...
python server.py
pause
