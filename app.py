import hmac
import json
import os
import platform
import subprocess
import urllib.error
import urllib.request
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Literal, Optional

from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

APP_DIR = Path(__file__).resolve().parent
load_dotenv(APP_DIR / ".env")

ACCESS_TOKEN = os.getenv("JARVIS_ACCESS_TOKEN", "").strip()
API_KEY = os.getenv("JARVIS_API_KEY", "").strip()
MODEL = os.getenv("JARVIS_MODEL", "gemini-3.8-flash").strip()
BASE_URL = os.getenv("JARVIS_BASE_URL", "https://generativelanguage.googleapis.com/v1beta/openai").strip().rstrip("/")
REQUEST_TIMEOUT = int(os.getenv("JARVIS_REQUEST_TIMEOUT", "45"))

app = FastAPI(title="JARVIS Personal AI", version="2.0.0")
app.mount("/static", StaticFiles(directory=APP_DIR / "static"), name="static")


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=8000)
    mode: Literal["auto", "online", "offline"] = "auto"


class CommandRequest(BaseModel):
    command: str = Field(min_length=1, max_length=120)


def require_auth(authorization: Optional[str]) -> None:
    if not ACCESS_TOKEN or ACCESS_TOKEN == "CHANGE_THIS_TO_A_LONG_RANDOM_SECRET":
        raise HTTPException(
            status_code=503,
            detail="JARVIS is not secured yet. Set a private JARVIS_ACCESS_TOKEN in .env and restart."
        )
    supplied = ""
    if authorization and authorization.startswith("Bearer "):
        supplied = authorization[7:].strip()
    if not supplied or not hmac.compare_digest(supplied, ACCESS_TOKEN):
        raise HTTPException(status_code=401, detail="Device not paired. Enter the correct JARVIS access token.")


def offline_reply(message: str) -> str:
    q = message.lower().strip()
    now = datetime.now()
    greetings = {"hello", "hi", "hey", "नमस्ते", "हेलो", "नमस्कार"}
    if q in greetings or q.startswith(("hello ", "hey ", "नमस्ते")):
        return "Hello! I am JARVIS. Online AI is not active, but my offline tools are ready."
    if any(x in q for x in ("what time", "current time", "time now", "समय", "टाइम")):
        return "The current laptop time is " + now.strftime("%I:%M %p") + "."
    if any(x in q for x in ("what date", "today's date", "current date", "date today", "तारीख", "आज की डेट")):
        return "Today is " + now.strftime("%A, %d %B %Y") + "."
    if q in {"help", "मदद", "सहायता"}:
        return (
            "Offline mode supports basic greetings, date/time, and approved laptop actions. "
            "For general questions, configure JARVIS_API_KEY and choose Online or Auto mode."
        )
    return (
        "I am in Offline mode and do not have a full offline language model. "
        "I can tell the date/time and perform the approved laptop actions. "
        "For general questions, connect the internet and configure JARVIS_API_KEY."
    )


def ask_online(message: str) -> str:
    if not API_KEY:
        raise RuntimeError("Online AI key not configured. Add JARVIS_API_KEY to .env and restart JARVIS.")
    if not BASE_URL.startswith("https://") and not BASE_URL.startswith("http://127.0.0.1"):
        raise RuntimeError("JARVIS_BASE_URL must use HTTPS (except local development providers).")

    body = {
        "model": MODEL,
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are JARVIS, a helpful personal assistant. Reply naturally and accurately. "
                    "Understand English and Hindi, and answer in the language the user uses. "
                    "Be clear when you are unsure. Never claim to have performed a device action "
                    "unless the local command endpoint confirms it."
                ),
            },
            {"role": "user", "content": message},
        ],
        "temperature": 0.6,
    }
    request = urllib.request.Request(
        BASE_URL + "/chat/completions",
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + API_KEY,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=REQUEST_TIMEOUT) as response:
            data = json.loads(response.read().decode("utf-8"))
        choices = data.get("choices") or []
        content = choices[0].get("message", {}).get("content") if choices else None
        if isinstance(content, list):
            content = "".join(
                part.get("text", "") for part in content if isinstance(part, dict)
            )
        if not isinstance(content, str) or not content.strip():
            raise RuntimeError("The AI provider returned an empty answer. Check the selected model/provider.")
        return content.strip()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")[:350]
        raise RuntimeError(f"AI provider returned HTTP {exc.code}: {detail}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Could not reach the AI provider: {exc.reason}") from exc
    except TimeoutError as exc:
        raise RuntimeError("The AI provider took too long to respond. Please try again.") from exc


def run_safe_command(command: str) -> str:
    q = command.lower().strip()
    system = platform.system().lower()

    if q in {"time", "what time is it", "समय बताओ"}:
        return datetime.now().strftime("It is %I:%M %p.")
    if q in {"date", "today's date", "तारीख बताओ"}:
        return datetime.now().strftime("Today is %A, %d %B %Y.")

    if system == "windows":
        allowed = {
            "open calculator": ["calc.exe"],
            "calculator खोलो": ["calc.exe"],
            "open notepad": ["notepad.exe"],
            "notepad खोलो": ["notepad.exe"],
            "open paint": ["mspaint.exe"],
        }
        if q in allowed:
            subprocess.Popen(allowed[q], shell=False)
            return "Done. I opened the requested app."
        if q in {"open browser", "browser खोलो"}:
            webbrowser.open("https://www.google.com")
            return "Done. I opened the browser."
    elif system == "darwin":
        allowed = {
            "open calculator": ["open", "-a", "Calculator"],
            "open text editor": ["open", "-a", "TextEdit"],
        }
        if q in allowed:
            subprocess.Popen(allowed[q], shell=False)
            return "Done. I opened the requested app."
    else:
        allowed = {
            "open calculator": ["gnome-calculator"],
            "open text editor": ["gedit"],
        }
        if q in allowed:
            try:
                subprocess.Popen(allowed[q], shell=False)
                return "Done. I opened the requested app."
            except FileNotFoundError:
                return "That app is not installed on this computer."

    return (
        "That command is not on JARVIS's safe allowlist. Try: "
        "'open calculator', 'open notepad', 'open paint', 'open browser', or 'समय बताओ'."
    )


@app.get("/")
def home():
    return FileResponse(APP_DIR / "static" / "index.html")


@app.get("/api/status")
def status(authorization: Optional[str] = Header(default=None)):
    require_auth(authorization)
    return {
        "online_configured": bool(API_KEY),
        "model": MODEL,
        "platform": platform.system(),
        "assistant": "JARVIS",
    }


@app.post("/api/chat")
def chat(req: ChatRequest, authorization: Optional[str] = Header(default=None)):
    require_auth(authorization)
    message = req.message.strip()
    if not message:
        raise HTTPException(status_code=400, detail="Please enter a message.")

    if req.mode == "offline":
        return {"reply": offline_reply(message), "mode": "offline"}

    if req.mode == "online":
        try:
            return {"reply": ask_online(message), "mode": "online"}
        except RuntimeError as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

    # Auto mode prefers a real online answer. It never disguises an API failure
    # as a successful offline AI answer.
    if API_KEY:
        try:
            return {"reply": ask_online(message), "mode": "online"}
        except RuntimeError as exc:
            return {
                "reply": offline_reply(message) + "\n\nOnline AI issue: " + str(exc),
                "mode": "offline",
                "warning": str(exc),
            }
    return {
        "reply": offline_reply(message) + "\n\nOnline AI is not configured. Add JARVIS_API_KEY to .env.",
        "mode": "offline",
        "warning": "Online AI key not configured.",
    }


@app.post("/api/command")
def command(req: CommandRequest, authorization: Optional[str] = Header(default=None)):
    require_auth(authorization)
    try:
        return {"result": run_safe_command(req.command)}
    except OSError as exc:
        raise HTTPException(status_code=500, detail="The requested app could not be opened.") from exc
