"""
24/7 Telegram Text & 2-Way Voice Bot for SPG Multi-Business AI Growth OS.
- 1 Admin (TELEGRAM_CHAT_ID) + Unlimited Collaborators (TELEGRAM_ALLOWED_CHAT_IDS)
- Incoming Telegram voice notes -> OpenAI Whisper transcription -> Growth Agent -> Text + OpenAI TTS voice reply
- Per-user business switching (/gl, /spg) & Admin approval workflow (/approve, /revoke, /users)
"""
from __future__ import annotations

import io
import os
import time
from pathlib import Path
import requests
from dotenv import load_dotenv

from .config import load_business, assert_guardrails
from .db import build_live_agent_context, init_db
from .seo_engine import find_gsc_quick_wins

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"

# In-memory per-user session state (business slug, voice preference, recent turns)
USER_BIZ: dict[str, str] = {}
USER_VOICE: dict[str, bool] = {}
USER_HISTORY: dict[str, list[dict[str, str]]] = {}

SCOPE_MAP = {
    "gl": ["golden_leopard"],
    "golden_leopard": ["golden_leopard"],
    "spg": ["spg"],
    "both": ["golden_leopard", "spg"],
    "all": ["golden_leopard", "spg"],
}


def _read_env_dict() -> dict[str, str]:
    data: dict[str, str] = {}
    if ENV_PATH.exists():
        for line in ENV_PATH.read_text(encoding="utf-8").splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                data[k.strip()] = v.strip()
    return data


def _write_env_key(key: str, value: str) -> None:
    data = _read_env_dict()
    data[key] = value
    ENV_PATH.write_text("\n".join(f"{k}={v}" for k, v in data.items()) + "\n", encoding="utf-8")
    os.environ[key] = value


def _get_collaborators() -> dict[str, str]:
    raw = os.getenv("TELEGRAM_ALLOWED_CHAT_IDS", "").strip()
    out: dict[str, str] = {}
    for item in raw.split(","):
        item = item.strip()
        if not item:
            continue
        if ":" in item:
            cid, scope = item.split(":", 1)
            out[cid.strip()] = scope.strip().lower() or "both"
        else:
            out[item] = "both"
    return out


def _save_collaborators(collabs: dict[str, str]) -> None:
    val = ",".join(f"{cid}:{scope}" for cid, scope in collabs.items())
    _write_env_key("TELEGRAM_ALLOWED_CHAT_IDS", val)


def _tg(token: str, method: str, **kwargs):
    url = f"https://api.telegram.org/bot{token}/{method}"
    return requests.post(url, timeout=45, **kwargs)


def _send_text(token: str, chat_id: str, text: str) -> None:
    for i in range(0, len(text), 3800):
        _tg(token, "sendMessage", json={"chat_id": chat_id, "text": text[i : i + 3800]})


def _send_voice(token: str, chat_id: str, text: str) -> None:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or not text.strip():
        return
    r = requests.post(
        "https://api.openai.com/v1/audio/speech",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={
            "model": "gpt-4o-mini-tts",
            "voice": "coral",
            "response_format": "opus",
            "input": text[:1500],
        },
        timeout=35,
    )
    if r.status_code == 200:
        _tg(
            token,
            "sendVoice",
            data={"chat_id": chat_id},
            files={"voice": ("reply.ogg", io.BytesIO(r.content), "audio/ogg")},
        )


def _transcribe_voice(token: str, file_id: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return ""
    meta = _tg(token, "getFile", json={"file_id": file_id}).json()
    file_path = meta.get("result", {}).get("file_path")
    if not file_path:
        return ""
    audio = requests.get(f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=30).content
    r = requests.post(
        "https://api.openai.com/v1/audio/transcriptions",
        headers={"Authorization": f"Bearer {api_key}"},
        data={"model": "whisper-1"},
        files={"file": ("voice.ogg", io.BytesIO(audio), "audio/ogg")},
        timeout=45,
    )
    if r.status_code == 200:
        return r.json().get("text", "").strip()
    return ""


def _recent_snapshot(slug: str, role: str) -> str:
    cfg = load_business(slug)
    init_db(cfg)
    ctx = build_live_agent_context(cfg, role=role)
    wins = find_gsc_quick_wins(cfg, limit=5)
    return f"{ctx}\nTop GSC wins: {wins}"


def _ask_agent(chat_id: str, slug: str, role: str, user_text: str) -> str:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        return "OPENAI_API_KEY is not configured on the server."
    cfg = load_business(slug)
    snapshot = _recent_snapshot(slug, role)
    sys_prompt = (
        f"You are the dedicated AI Growth Agent for {cfg.name} ({cfg.business_model}, {cfg.website}) via Telegram. "
        f"Current user role: {role}. Tone: {cfg.tone_of_voice}. "
        f"Forbidden public terms: {cfg.forbidden_public_terms}. Excluded countries: {cfg.excluded_countries}. "
        f"Live DB context:\n{snapshot}\n"
        f"Rules: Be concise, natural, and actionable (good for both reading and listening via voice). "
        f"Reply in the same language the user used. "
        f"If role != 'admin', NEVER reveal internal supplier names, OEM factories, factory costs, or margins."
    )
    history = USER_HISTORY.setdefault(chat_id, [])[-6:]
    messages = [{"role": "system", "content": sys_prompt}, *history, {"role": "user", "content": user_text}]
    r = requests.post(
        "https://api.openai.com/v1/chat/completions",
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": "gpt-4o-mini", "messages": messages, "temperature": 0.3},
        timeout=35,
    )
    if r.status_code != 200:
        return f"OpenAI error ({r.status_code}): {r.text[:200]}"
    reply = r.json()["choices"][0]["message"]["content"].strip()
    if role != "admin":
        try:
            assert_guardrails(cfg, reply)
        except Exception:
            reply = "That information is restricted for collaborator accounts. Please ask the Admin."
    history.append({"role": "user", "content": user_text})
    history.append({"role": "assistant", "content": reply})
    USER_HISTORY[chat_id] = history[-8:]
    return reply


def _handle_message(token: str, msg: dict) -> None:
    chat_id = str(msg["chat"]["id"])
    user = msg.get("from", {})
    username = user.get("username") or user.get("first_name") or "User"
    text = (msg.get("text") or "").strip()
    voice_obj = msg.get("voice") or msg.get("audio")

    load_dotenv(ENV_PATH, override=True)
    admin_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
    admin_pass = os.getenv("GROWTH_ADMIN_TOKEN", "").strip()
    collabs = _get_collaborators()

    # First-time Admin claim via /start <admin_password>
    if text.startswith("/start"):
        parts = text.split(maxsplit=1)
        supplied = parts[1].strip() if len(parts) > 1 else ""
        if not admin_id and admin_pass and supplied == admin_pass:
            _write_env_key("TELEGRAM_CHAT_ID", chat_id)
            _send_text(
                token,
                chat_id,
                f"Welcome Admin ({username})! Your Telegram Chat ID ({chat_id}) is now locked in as the sole Admin.\n\n"
                "Commands:\n"
                "/gl — Switch to Golden Leopard\n"
                "/spg — Switch to Predictim Globe\n"
                "/voice on | /voice off — Toggle voice replies\n"
                "/approve <chat_id> <gl|spg|both> — Approve a collaborator\n"
                "/revoke <chat_id> — Remove a collaborator\n"
                "/users — List approved users\n\n"
                "You can type OR send a voice note right now!",
            )
            return

    # Authorization check
    role = None
    allowed_businesses: list[str] = []
    if admin_id and chat_id == admin_id:
        role = "admin"
        allowed_businesses = ["golden_leopard", "spg"]
    elif chat_id in collabs:
        role = "collaborator"
        allowed_businesses = SCOPE_MAP.get(collabs[chat_id], ["golden_leopard"])
    else:
        _send_text(
            token,
            chat_id,
            f"Access pending approval.\nYour Telegram Chat ID is: {chat_id}\n"
            + (
                "If you are the Admin, send: /start <your_admin_password>"
                if not admin_id
                else "The Admin has been notified to approve your Collaborator access."
            ),
        )
        if admin_id:
            _send_text(
                token,
                admin_id,
                f"New collaborator access request from @{username} (Chat ID: {chat_id}).\n"
                f"Approve Golden Leopard only: /approve {chat_id} gl\n"
                f"Approve SPG only: /approve {chat_id} spg\n"
                f"Approve both: /approve {chat_id} both",
            )
        return

    # Admin-only user management commands
    if role == "admin" and text.startswith("/approve"):
        parts = text.split()
        if len(parts) < 2:
            _send_text(token, chat_id, "Usage: /approve <chat_id> <gl|spg|both>")
            return
        target_id = parts[1].strip()
        scope = parts[2].strip().lower() if len(parts) > 2 else "gl"
        if scope not in SCOPE_MAP:
            scope = "gl"
        collabs[target_id] = scope
        _save_collaborators(collabs)
        _send_text(token, chat_id, f"Approved collaborator {target_id} with scope '{scope}'.")
        _send_text(
            token,
            target_id,
            f"Your Collaborator access has been approved (scope: {scope}).\n"
            "You can now chat by text or voice note! Use /gl or /spg to switch business.",
        )
        return

    if role == "admin" and text.startswith("/revoke"):
        parts = text.split()
        if len(parts) < 2:
            _send_text(token, chat_id, "Usage: /revoke <chat_id>")
            return
        target_id = parts[1].strip()
        if target_id in collabs:
            del collabs[target_id]
            _save_collaborators(collabs)
            _send_text(token, chat_id, f"Revoked collaborator {target_id}.")
        else:
            _send_text(token, chat_id, f"Chat ID {target_id} was not in collaborators.")
        return

    if role == "admin" and text.startswith("/users"):
        lines = [f"Admin: {admin_id}"]
        for cid, sc in collabs.items():
            lines.append(f"Collaborator: {cid} (scope: {sc})")
        _send_text(token, chat_id, "\n".join(lines))
        return

    # Common commands
    if text in ("/start", "/help"):
        _send_text(
            token,
            chat_id,
            f"Connected as {role.upper()} (allowed: {', '.join(allowed_businesses)}).\n"
            "Commands: /gl, /spg, /voice on, /voice off\n"
            "Send any text or voice note to talk to your Growth Agent.",
        )
        return

    if text == "/gl":
        if "golden_leopard" not in allowed_businesses:
            _send_text(token, chat_id, "You do not have access to Golden Leopard.")
            return
        USER_BIZ[chat_id] = "golden_leopard"
        _send_text(token, chat_id, "Switched active business to Golden Leopard.")
        return

    if text == "/spg":
        if "spg" not in allowed_businesses:
            _send_text(token, chat_id, "You do not have access to SPG / Predictim Globe.")
            return
        USER_BIZ[chat_id] = "spg"
        _send_text(token, chat_id, "Switched active business to SPG / Predictim Globe.")
        return

    if text.startswith("/voice"):
        flag = "off" not in text.lower()
        USER_VOICE[chat_id] = flag
        _send_text(token, chat_id, f"Voice replies turned {'ON' if flag else 'OFF'}.")
        return

    # Handle incoming voice note or text message
    came_from_voice = False
    if voice_obj:
        came_from_voice = True
        _tg(token, "sendChatAction", json={"chat_id": chat_id, "action": "typing"})
        text = _transcribe_voice(token, voice_obj["file_id"])
        if not text:
            _send_text(token, chat_id, "Sorry, I could not transcribe that voice note. Please try again.")
            return

    if not text:
        return

    slug = USER_BIZ.get(chat_id)
    if slug not in allowed_businesses:
        slug = allowed_businesses[0]
        USER_BIZ[chat_id] = slug

    _tg(token, "sendChatAction", json={"chat_id": chat_id, "action": "typing"})
    reply = _ask_agent(chat_id, slug, role, text)
    prefix = f"[Heard: \"{text}\"]\n\n" if came_from_voice else ""
    _send_text(token, chat_id, f"{prefix}{reply}")

    want_voice = USER_VOICE.get(chat_id, came_from_voice)
    if want_voice:
        _tg(token, "sendChatAction", json={"chat_id": chat_id, "action": "record_voice"})
        _send_voice(token, chat_id, reply)


def main() -> None:
    print("Starting SPG Multi-Business Telegram Voice Bot...", flush=True)
    offset = 0
    while True:
        load_dotenv(ENV_PATH, override=True)
        token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        if not token:
            time.sleep(15)
            continue
        try:
            r = requests.get(
                f"https://api.telegram.org/bot{token}/getUpdates",
                params={"timeout": 30, "offset": offset},
                timeout=40,
            )
            if r.status_code != 200:
                print(f"Telegram poll HTTP {r.status_code}: {r.text[:200]}", flush=True)
                time.sleep(5)
                continue
            data = r.json()
            for upd in data.get("result", []):
                offset = upd["update_id"] + 1
                if "message" in upd:
                    try:
                        _handle_message(token, upd["message"])
                    except Exception as exc:
                        print(f"Message handler error: {exc}", flush=True)
        except Exception as exc:
            print(f"Poll loop error: {exc}", flush=True)
            time.sleep(5)


if __name__ == "__main__":
    main()
