@echo off
cd /d "%~dp0"
echo Enabling Tailscale Funnel for local port 8765 ...
echo Paste your Tailscale HTTPS URL + /mcp into Gemini Custom Apps.
echo Example: https://your-machine.your-tailnet.ts.net/mcp
echo.
tailscale funnel 8765
pause
