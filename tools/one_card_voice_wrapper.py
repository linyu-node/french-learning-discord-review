#!/usr/bin/env python3
from __future__ import annotations

import argparse
import hashlib
import json
import math
import mimetypes
import os
import random
import re
import subprocess
import sys
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parent.parent
HOME_DIR = Path.home()
OPENCLAW_HOME = Path(os.environ.get("OPENCLAW_HOME", HOME_DIR / ".openclaw")).expanduser()
WORKSPACE = Path(os.environ.get("FRENCH_LEARNING_WORKSPACE", REPO_ROOT)).expanduser().resolve()
AUTOMATION_ROOT = Path(
    os.environ.get(
        "DUOLINGO_REVIEW_AUTOMATION_DIR",
        OPENCLAW_HOME / "workspace/automation/duolingo-review",
    )
).expanduser()
AUTOMATION_CONFIG = Path(
    os.environ.get("DUOLINGO_REVIEW_AUTOMATION_CONFIG", AUTOMATION_ROOT / "config.json")
).expanduser()
AUTOMATION_STATE = Path(
    os.environ.get("DUOLINGO_REVIEW_AUTOMATION_STATE", AUTOMATION_ROOT / "state.json")
).expanduser()
OPENCLAW_CONFIG_PATH = Path(
    os.environ.get("OPENCLAW_CONFIG_PATH", OPENCLAW_HOME / "openclaw.json")
).expanduser()
SECRETS_PATH = Path(
    os.environ.get("OPENCLAW_SECRETS_PATH", OPENCLAW_HOME / "secrets.json")
).expanduser()
INDEX_PATH = WORKSPACE / ".tmp/openclaw-spikes/index-builder-c1/full-index-dry-run.jsonl"
STATE_DIR = WORKSPACE / "state/voice-wrapper-one-card"
CACHE_ROOT = WORKSPACE / "state/audio-cache/one-card-voice-wrapper-v1"
DISCORD_REVIEW_STATE_DIR = WORKSPACE / "state/discord-review"
DISCORD_REVIEW_RECENT_PATH = DISCORD_REVIEW_STATE_DIR / "recent-sent.json"
DISCORD_REVIEW_RUNS_DIR = DISCORD_REVIEW_STATE_DIR / "runs"
DISCORD_REVIEW_CONFIG_PATH = DISCORD_REVIEW_STATE_DIR / "config.json"
CALLBACK_STATE_PATH = STATE_DIR / "callback-listener-state.json"
CALLBACK_BATCH_DIR = STATE_DIR / "button-batch-runs"
SEQUENTIAL_BATCH_DIR = STATE_DIR / "sequential-batch-runs"
GUIDED_BATCH_DIR = STATE_DIR / "guided-batch-runs"
ACTIVE_CALLBACKS_PATH = STATE_DIR / "active-button-callbacks.json"
PIPELINE_VERSION = "v1"
VOICE_NAME = "Thomas (Enhanced)"
VOICE_SLUG = "thomas-enhanced"
RATE = 150
CALLBACK_PREFIX = "frread:"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp", ".gif"}


@dataclass
class IndexEntry:
    image_path: str
    image_filename: str
    extracted_french_text: str
    ocr_confidence: float
    extraction_status: str
    error_message: str


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def log(message: str, *, error: bool = False) -> None:
    stream = sys.stderr if error else sys.stdout
    print(f"[{datetime.now().isoformat(timespec='seconds')}] {message}", file=stream)


def load_json(path: Path):
    with path.open("r", encoding="utf-8") as fh:
        return json.load(fh)


def load_json_default(path: Path, default):
    if not path.exists():
        return default
    return load_json(path)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = path.with_suffix(path.suffix + ".tmp")
    with tmp_path.open("w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    tmp_path.replace(path)


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(record, ensure_ascii=False) + "\n")


def sha12(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()[:12]


def slugify(value: str) -> str:
    value = unicodedata.normalize("NFKD", value)
    value = "".join(ch if ch.isalnum() else "-" for ch in value.lower())
    value = re.sub(r"-{2,}", "-", value).strip("-")
    return value or "item"


def looks_like_ocr_garbage(fragment: str) -> bool:
    fragment = fragment.strip()
    if not fragment:
        return False
    if not any(ch.isalpha() or ch.isdigit() for ch in fragment):
        return True

    letters = sum(ch.isalpha() for ch in fragment)
    digits = sum(ch.isdigit() for ch in fragment)
    spaces = sum(ch.isspace() for ch in fragment)
    punctuation = len(fragment) - letters - digits - spaces
    words = [part for part in re.split(r"\s+", fragment) if part]
    ascii_upper_words = sum(part.isascii() and part.isupper() and len(part) >= 3 for part in words)
    lowercase_letters = sum(ch.isalpha() and ch.islower() for ch in fragment)
    uppercase_letters = sum(ch.isalpha() and ch.isupper() for ch in fragment)

    # OCR debris often mixes digits and punctuation, or leaves all-caps shards.
    if digits > 0 and punctuation > 0:
        return True
    if digits >= max(1, letters):
        return True
    if ascii_upper_words > 0 and punctuation > 0:
        return True
    if uppercase_letters >= 3 and lowercase_letters == 0 and punctuation > 0:
        return True
    if letters > 0 and (punctuation / max(1, len(fragment))) >= 0.3:
        return True
    return False


def normalize_text(text: str) -> str:
    text = unicodedata.normalize("NFC", text)
    text = re.sub(r"\s+", " ", text).strip()
    match = re.match(r"^(.*?[.!?])\s+(.+)$", text)
    if match and looks_like_ocr_garbage(match.group(2)):
        text = match.group(1).strip()
    return text


def load_index(path: Path) -> list[IndexEntry]:
    entries: list[IndexEntry] = []
    with path.open("r", encoding="utf-8") as fh:
        for line in fh:
            raw = json.loads(line)
            entries.append(
                IndexEntry(
                    image_path=raw["image_path"],
                    image_filename=raw["image_filename"],
                    extracted_french_text=raw.get("extracted_french_text", ""),
                    ocr_confidence=float(raw.get("ocr_confidence", 0.0) or 0.0),
                    extraction_status=raw.get("extraction_status", ""),
                    error_message=raw.get("error_message", ""),
                )
            )
    return entries


def resolve_entry(entries: list[IndexEntry], ref: str) -> IndexEntry:
    ref_path = Path(ref).expanduser()
    abs_ref = str(ref_path.resolve()) if ref_path.exists() else None
    if abs_ref:
        for entry in entries:
            if entry.image_path == abs_ref:
                return entry

    for entry in entries:
        if entry.image_filename == ref:
            return entry

    if ref.isdigit():
        candidates = [
            entry for entry in entries
            if re.fullmatch(rf"FF - {re.escape(ref)}\.[^.]+", entry.image_filename)
        ]
        if len(candidates) == 1:
            return candidates[0]

    raise SystemExit(f"Could not resolve image ref: {ref}")


def scan_images(root: Path) -> list[Path]:
    return sorted(
        p for p in root.rglob("*")
        if p.is_file() and p.suffix.lower() in IMAGE_EXTS
    )


def choose_images(images: list[Path], state: dict, count: int, recent_limit: int) -> list[str]:
    recent_paths = [item["path"] for item in state.get("recent_sent", [])]
    recent_set = set(recent_paths[:recent_limit])
    eligible = [str(p) for p in images if str(p) not in recent_set]
    all_paths = [str(p) for p in images]
    pool = eligible if len(eligible) >= count else all_paths
    if len(pool) <= count:
        chosen = pool[:]
        random.shuffle(chosen)
        return chosen
    return random.sample(pool, count)


def build_card_id(entry: IndexEntry) -> str:
    match = re.fullmatch(r"FF - (\d+)\.[^.]+", entry.image_filename)
    if match:
        return f"ff-{match.group(1)}"
    return slugify(Path(entry.image_filename).stem)


def build_callback_key(run_id: str, entry: IndexEntry, index: int) -> str:
    return f"{CALLBACK_PREFIX}{run_id}:{index}:{build_card_id(entry)}"


def build_next_callback_key(run_id: str, next_index: int) -> str:
    return f"{CALLBACK_PREFIX}next:{run_id}:{next_index}"


def resolve_entry_from_card_id(entries: list[IndexEntry], card_id: str) -> IndexEntry:
    matches = [entry for entry in entries if build_card_id(entry) == card_id]
    if len(matches) == 1:
        return matches[0]
    raise RuntimeError(f"Could not resolve callback card id: {card_id}")


def build_cache_id(entry: IndexEntry, normalized_text: str) -> str:
    image_slug = slugify(Path(entry.image_filename).stem)
    image_hash = sha12(entry.image_path)
    text_hash = sha12(normalized_text)
    return f"{image_slug}__{image_hash}__{text_hash}__{VOICE_SLUG}__r{RATE}__{PIPELINE_VERSION}"


def load_active_callbacks() -> dict:
    return load_json_default(ACTIVE_CALLBACKS_PATH, {"callbacks": {}, "updated_at": None})


def save_active_callbacks(data: dict) -> None:
    save_json(ACTIVE_CALLBACKS_PATH, data)


def register_active_callback(callback_key: str, payload: dict) -> None:
    data = load_active_callbacks()
    callbacks = data.setdefault("callbacks", {})
    callbacks[callback_key] = payload
    # Keep the file bounded by timestamp recency.
    if len(callbacks) > 200:
        ordered = sorted(
            callbacks.items(),
            key=lambda item: item[1].get("registered_at", ""),
            reverse=True,
        )[:200]
        data["callbacks"] = dict(ordered)
    data["updated_at"] = now_iso()
    save_active_callbacks(data)


def resolve_active_callback(callback_key: str) -> dict | None:
    data = load_active_callbacks()
    return data.get("callbacks", {}).get(callback_key)


def synthesize_to_caf(text: str, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "say",
        "-v", VOICE_NAME,
        "-r", str(RATE),
        "-o", str(output_path),
        "--data-format=LEI16@48000",
        text,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "say failed")


def transcode_to_ogg(source_path: Path, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-y",
        "-i", str(source_path),
        "-c:a", "libopus",
        "-b:a", "64k",
        "-vbr", "on",
        "-compression_level", "10",
        "-ar", "48000",
        "-ac", "1",
        str(output_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "ffmpeg failed")


def ffprobe_duration(path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "ffprobe failed")
    return float(proc.stdout.strip())


def read_telegram_token() -> str:
    secrets = load_json(SECRETS_PATH)
    token = (
        secrets.get("channels", {}).get("telegram", {}).get("botToken")
        or secrets.get("channels", {}).get("telegram", {}).get("accounts", {}).get("default", {}).get("botToken")
    )
    if not token:
        raise SystemExit("Telegram bot token is empty")
    return token


def read_default_target() -> str:
    config = load_json(AUTOMATION_CONFIG)
    target = str(config["telegram_target"])
    if not target:
        raise SystemExit(f"telegram_target missing in {AUTOMATION_CONFIG}")
    return target


def read_discord_review_config() -> dict:
    if not DISCORD_REVIEW_CONFIG_PATH.exists():
        return {}
    return load_json(DISCORD_REVIEW_CONFIG_PATH)


def get_nested(data: dict, path: list[str]):
    current = data
    for key in path:
        if not isinstance(current, dict):
            return None
        current = current.get(key)
    return current


def read_openclaw_secretref_token(path: list[str]) -> str:
    if not OPENCLAW_CONFIG_PATH.exists() or not SECRETS_PATH.exists():
        return ""

    config = load_json(OPENCLAW_CONFIG_PATH)
    secret_ref = get_nested(config, path)
    if not isinstance(secret_ref, dict):
        return ""
    if secret_ref.get("source") != "file" or secret_ref.get("provider") != "filemain":
        return ""
    expected_id = "/" + "/".join(path)
    if secret_ref.get("id") != expected_id:
        return ""

    secrets = load_json(SECRETS_PATH)
    token = get_nested(secrets, path)
    return token.strip() if isinstance(token, str) else ""


def read_discord_token(token_env_var: str) -> str:
    token = os.environ.get(token_env_var, "").strip()
    if token:
        return token

    for path in (
        ["channels", "discord", "accounts", "default", "token"],
        ["channels", "discord", "accounts", "default", "botToken"],
    ):
        token = read_openclaw_secretref_token(path)
        if token:
            return token

    raise SystemExit(
        "Discord bot token is empty. Set environment variable: "
        f"{token_env_var} or configure channels.discord.accounts.default.token "
        "or channels.discord.accounts.default.botToken in OpenClaw secrets."
    )


def encode_multipart(fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> tuple[bytes, str]:
    boundary = f"----OpenClaw{uuid.uuid4().hex}"
    chunks: list[bytes] = []
    for name, value in fields.items():
        chunks.extend([
            f"--{boundary}\r\n".encode(),
            f'Content-Disposition: form-data; name="{name}"\r\n\r\n'.encode(),
            str(value).encode("utf-8"),
            b"\r\n",
        ])
    for field_name, (filename, payload, content_type) in files.items():
        chunks.extend([
            f"--{boundary}\r\n".encode(),
            (
                f'Content-Disposition: form-data; name="{field_name}"; '
                f'filename="{filename}"\r\n'
            ).encode(),
            f"Content-Type: {content_type}\r\n\r\n".encode(),
            payload,
            b"\r\n",
        ])
    chunks.append(f"--{boundary}--\r\n".encode())
    body = b"".join(chunks)
    return body, f"multipart/form-data; boundary={boundary}"


def telegram_api_json(token: str, method: str, payload: dict) -> dict:
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram {method} failed: {exc.code} {detail}") from exc
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data}")
    return data


def telegram_call(token: str, method: str, fields: dict[str, str], files: dict[str, tuple[str, bytes, str]]) -> dict:
    body, content_type = encode_multipart(fields, files)
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/{method}",
        data=body,
        headers={"Content-Type": content_type},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Telegram {method} failed: {exc.code} {detail}") from exc
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method} failed: {data}")
    return data


def telegram_send_photo(
    token: str,
    target: str,
    image_path: Path,
    caption: str | None,
    *,
    reply_markup: dict | None = None,
) -> dict:
    mime_type = mimetypes.guess_type(str(image_path))[0] or "image/jpeg"
    fields = {"chat_id": target}
    if caption:
        fields["caption"] = caption
    if reply_markup:
        fields["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    files = {"photo": (image_path.name, image_path.read_bytes(), mime_type)}
    return telegram_call(token, "sendPhoto", fields, files)


def telegram_send_voice(
    token: str,
    target: str,
    voice_path: Path,
    duration_seconds: float,
    caption: str | None,
    *,
    reply_to_message_id: int | None = None,
    reply_markup: dict | None = None,
) -> dict:
    fields = {
        "chat_id": target,
        "duration": str(max(1, math.ceil(duration_seconds))),
    }
    if caption:
        fields["caption"] = caption
    if reply_to_message_id is not None:
        fields["reply_to_message_id"] = str(reply_to_message_id)
    if reply_markup:
        fields["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    files = {"voice": (voice_path.name, voice_path.read_bytes(), "audio/ogg")}
    return telegram_call(token, "sendVoice", fields, files)


def telegram_send_document(
    token: str,
    target: str,
    document_path: Path,
    caption: str | None,
    *,
    reply_to_message_id: int | None = None,
    reply_markup: dict | None = None,
) -> dict:
    fields = {"chat_id": target}
    if caption:
        fields["caption"] = caption
    if reply_to_message_id is not None:
        fields["reply_to_message_id"] = str(reply_to_message_id)
    if reply_markup:
        fields["reply_markup"] = json.dumps(reply_markup, ensure_ascii=False)
    files = {"document": (document_path.name, document_path.read_bytes(), "audio/ogg")}
    return telegram_call(token, "sendDocument", fields, files)


def telegram_send_audio_delivery(
    token: str,
    target: str,
    audio_path: Path,
    duration_seconds: float,
    caption: str | None,
    delivery_format: str,
    *,
    reply_to_message_id: int | None = None,
    reply_markup: dict | None = None,
) -> dict:
    if delivery_format == "voice":
        return telegram_send_voice(
            token,
            target,
            audio_path,
            duration_seconds,
            caption,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )
    if delivery_format == "document":
        return telegram_send_document(
            token,
            target,
            audio_path,
            caption,
            reply_to_message_id=reply_to_message_id,
            reply_markup=reply_markup,
        )
    raise ValueError(f"Unsupported delivery format: {delivery_format}")


def telegram_get_updates(token: str, *, offset: int | None, timeout_seconds: int, allowed_updates: list[str]) -> dict:
    payload = {
        "timeout": timeout_seconds,
        "allowed_updates": allowed_updates,
    }
    if offset is not None:
        payload["offset"] = offset
    return telegram_api_json(token, "getUpdates", payload)


def telegram_answer_callback_query(token: str, callback_query_id: str, text: str | None = None) -> dict:
    payload = {"callback_query_id": callback_query_id}
    if text:
        payload["text"] = text
    return telegram_api_json(token, "answerCallbackQuery", payload)


def discord_call(
    token: str,
    channel_id: str,
    payload: dict,
    files: dict[str, tuple[str, bytes, str]],
) -> dict:
    import subprocess

    cmd = [
        "curl",
        "-sS",
        "-X", "POST",
        "-H", f"Authorization: Bot {token}",
        "-F", f"payload_json={json.dumps(payload, ensure_ascii=False)}",
    ]

    temp_paths = []
    try:
        for field_name, (filename, file_payload, content_type) in files.items():
            tmp_path = Path("/tmp") / f"discord-upload-{uuid.uuid4().hex}-{filename}"
            tmp_path.write_bytes(file_payload)
            temp_paths.append(tmp_path)
            cmd.extend(["-F", f"{field_name}=@{tmp_path};filename={filename};type={content_type}"])

        cmd.append(f"https://discord.com/api/v10/channels/{channel_id}/messages")

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
        if proc.returncode != 0:
            raise RuntimeError(f"Discord curl failed: {proc.returncode} {proc.stderr.strip()}")

        data = json.loads(proc.stdout)
        if isinstance(data, dict) and data.get("code"):
            raise RuntimeError(f"Discord create message failed: {data}")
        return data
    finally:
        for tmp_path in temp_paths:
            try:
                tmp_path.unlink()
            except FileNotFoundError:
                pass


def discord_send_attachment(
    token: str,
    channel_id: str,
    file_path: Path,
    *,
    content: str | None = None,
) -> dict:
    mime_type = mimetypes.guess_type(str(file_path))[0] or "application/octet-stream"
    payload = {}
    if content:
        payload["content"] = content
    return discord_call(
        token,
        channel_id,
        payload,
        {"files[0]": (file_path.name, file_path.read_bytes(), mime_type)},
    )


def build_button_markup(callback_data: str) -> dict:
    return {
        "inline_keyboard": [[{
            "text": "🔊 朗讀法語",
            "callback_data": callback_data,
        }]]
    }


def build_next_button_markup(callback_data: str) -> dict:
    return {
        "inline_keyboard": [[{
            "text": "下一張",
            "callback_data": callback_data,
        }]]
    }


def generate_or_reuse_audio(entry: IndexEntry, normalized_text: str, cache_root: Path) -> tuple[str, Path, Path, Path, float]:
    cache_id = build_cache_id(entry, normalized_text)
    cache_dir = cache_root / cache_id
    source_caf = cache_dir / "source.caf"
    voice_ogg = cache_dir / "voice.ogg"
    metadata_path = cache_dir / "metadata.json"

    if metadata_path.exists() and voice_ogg.exists():
        metadata = load_json(metadata_path)
        duration_seconds = float(metadata["duration_seconds"])
        return cache_id, cache_dir, source_caf, voice_ogg, duration_seconds

    cache_dir.mkdir(parents=True, exist_ok=True)
    synthesize_to_caf(normalized_text, source_caf)
    transcode_to_ogg(source_caf, voice_ogg)
    duration_seconds = ffprobe_duration(voice_ogg)
    metadata = {
        "cache_id": cache_id,
        "created_at": now_iso(),
        "pipeline_version": PIPELINE_VERSION,
        "image_path": entry.image_path,
        "image_filename": entry.image_filename,
        "text_hash": sha12(normalized_text),
        "normalized_text": normalized_text,
        "voice_name": VOICE_NAME,
        "voice_slug": VOICE_SLUG,
        "rate": RATE,
        "source_caf_path": str(source_caf),
        "voice_ogg_path": str(voice_ogg),
        "duration_seconds": duration_seconds,
    }
    metadata_path.write_text(json.dumps(metadata, ensure_ascii=False, indent=2), encoding="utf-8")
    return cache_id, cache_dir, source_caf, voice_ogg, duration_seconds


def load_cached_audio(entry: IndexEntry, normalized_text: str, cache_root: Path) -> tuple[str, Path, Path, Path, float] | None:
    cache_id = build_cache_id(entry, normalized_text)
    cache_dir = cache_root / cache_id
    source_caf = cache_dir / "source.caf"
    voice_ogg = cache_dir / "voice.ogg"
    metadata_path = cache_dir / "metadata.json"
    if not metadata_path.exists() or not voice_ogg.exists():
        return None
    metadata = load_json(metadata_path)
    duration_seconds = float(metadata["duration_seconds"])
    return cache_id, cache_dir, source_caf, voice_ogg, duration_seconds


def load_entries(index_path: Path) -> list[IndexEntry]:
    if not index_path.exists():
        raise SystemExit(f"OCR index not found: {index_path}")
    return load_index(index_path)


def resolve_preparable_card(
    raw_path: str,
    *,
    entry_by_path: dict[str, IndexEntry],
    cache_root: Path,
    require_cached_audio: bool = False,
) -> tuple[dict | None, dict | None]:
    entry = entry_by_path.get(raw_path)
    if not entry:
        return None, {
            "image_path": raw_path,
            "image_filename": Path(raw_path).name,
            "reason": "missing_index",
            "status": "skipped",
        }
    if entry.extraction_status != "success":
        return None, {
            "image_path": raw_path,
            "image_filename": entry.image_filename,
            "reason": f"ocr_status:{entry.extraction_status}",
            "status": "skipped",
        }
    if not entry.extracted_french_text.strip():
        return None, {
            "image_path": raw_path,
            "image_filename": entry.image_filename,
            "reason": "empty_text",
            "status": "skipped",
        }

    normalized_text = normalize_text(entry.extracted_french_text)
    if require_cached_audio:
        cached = load_cached_audio(entry, normalized_text, cache_root)
        if not cached:
            raise SystemExit(f"Missing cached audio for {entry.image_filename}")
        cache_id, cache_dir, source_caf, voice_ogg, duration_seconds = cached
    else:
        cache_id, cache_dir, source_caf, voice_ogg, duration_seconds = generate_or_reuse_audio(
            entry,
            normalized_text,
            cache_root,
        )

    return {
        "entry": entry,
        "normalized_text": normalized_text,
        "cache_id": cache_id,
        "cache_dir": str(cache_dir),
        "source_caf_path": str(source_caf),
        "voice_ogg_path": str(voice_ogg),
        "duration_seconds": duration_seconds,
    }, None


def prepare_batch_cards(
    *,
    count: int,
    recent_limit: int,
    index_path: Path,
    cache_root: Path,
    selection_state_path: Path,
    require_cached_audio: bool = False,
) -> list[dict]:
    config = load_json(AUTOMATION_CONFIG)
    image_dir = Path(config["image_dir"]).expanduser()
    images = scan_images(image_dir)
    if not images:
        raise SystemExit(f"No images found under: {image_dir}")

    entries = load_entries(index_path)
    entry_by_path = {entry.image_path: entry for entry in entries}
    state = load_json_default(selection_state_path, {"recent_sent": []})

    if require_cached_audio:
        cached_paths: list[str] = []
        for entry in entries:
            if entry.extraction_status != "success" or not entry.extracted_french_text.strip():
                continue
            normalized_text = normalize_text(entry.extracted_french_text)
            if load_cached_audio(entry, normalized_text, cache_root):
                cached_paths.append(entry.image_path)
        cached_images = [Path(path) for path in cached_paths if Path(path).exists()]
        if len(cached_images) < count:
            raise SystemExit(
                f"Only {len(cached_images)} cards have cached audio, fewer than requested count {count}."
            )
        chosen = choose_images(cached_images, state, count, recent_limit)
    else:
        chosen = choose_images(images, state, min(count, len(images)), recent_limit)
    prepared: list[dict] = []

    for raw_path in chosen:
        item, skipped = resolve_preparable_card(
            raw_path,
            entry_by_path=entry_by_path,
            cache_root=cache_root,
            require_cached_audio=require_cached_audio,
        )
        if skipped:
            log(f"Skipping {skipped['image_filename']}: {skipped['reason']}", error=True)
            continue
        prepared.append(item)

    return prepared


def prepare_discord_review_batch(
    *,
    count: int,
    recent_limit: int,
    index_path: Path,
    cache_root: Path,
    selection_state_path: Path,
) -> tuple[list[dict], dict]:
    config = load_json(AUTOMATION_CONFIG)
    image_dir = Path(config["image_dir"]).expanduser()
    images = scan_images(image_dir)
    if not images:
        raise SystemExit(f"No images found under: {image_dir}")

    entries = load_entries(index_path)
    entry_by_path = {entry.image_path: entry for entry in entries}
    state = load_json_default(selection_state_path, {"recent_sent": []})
    recent_paths = [item["path"] for item in state.get("recent_sent", [])]
    recent_set = set(recent_paths[:recent_limit])
    eligible_paths = [str(p) for p in images if str(p) not in recent_set]
    selection_pool = eligible_paths if len(eligible_paths) >= count else [str(p) for p in images]

    chosen = choose_images(images, state, min(count, len(images)), recent_limit)
    attempted_paths = set(chosen)
    prepared: list[dict] = []
    skipped_candidates: list[dict] = []

    candidate_queue = list(chosen)
    while candidate_queue and len(prepared) < count:
        raw_path = candidate_queue.pop(0)
        item, skipped = resolve_preparable_card(
            raw_path,
            entry_by_path=entry_by_path,
            cache_root=cache_root,
            require_cached_audio=False,
        )
        if skipped:
            skipped_candidates.append(skipped)
            log(f"Skipping {skipped['image_filename']}: {skipped['reason']}", error=True)
            for replacement in selection_pool:
                if replacement in attempted_paths:
                    continue
                attempted_paths.add(replacement)
                candidate_queue.append(replacement)
                break
            continue
        prepared.append(item)

    summary = {
        "requested_count": count,
        "prepared_count": len(prepared),
        "attempted_count": len(attempted_paths),
        "skipped_count": len(skipped_candidates),
        "recent_limit_used": recent_limit,
        "selection_mode": "telegram_style_random_with_refill",
    }
    return prepared, {
        "selection_summary": summary,
        "skipped_candidates": skipped_candidates,
    }


def save_discord_review_state(state: dict) -> None:
    save_json(DISCORD_REVIEW_RECENT_PATH, state)


def update_discord_recent_history(results: list[dict], *, run_id: str, recent_limit: int) -> None:
    state = load_json_default(DISCORD_REVIEW_RECENT_PATH, {
        "transport": "discord",
        "mode": "daily_review_v1",
        "recent_limit": recent_limit,
        "recent_sent": [],
        "history": [],
        "last_run": None,
        "last_count": 0,
        "created_at": now_iso(),
        "updated_at": now_iso(),
    })
    recent_sent = state.get("recent_sent", [])
    history = state.get("history", [])
    timestamp = now_iso()
    new_items = [{
        "path": item["image_path"],
        "image_filename": item["image_filename"],
        "card_id": item["card_id"],
        "run_id": run_id,
        "sent_at": item["sent_at"],
    } for item in results]
    state["transport"] = "discord"
    state["mode"] = "daily_review_v1"
    state["recent_limit"] = recent_limit
    state["recent_sent"] = (new_items + recent_sent)[:max(recent_limit, len(new_items))]
    state["history"] = ([{
        "run_id": run_id,
        "count": len(results),
        "sent_at": timestamp,
        "cards": [item["card_id"] for item in results],
    }] + history)[:180]
    state["last_run"] = run_id
    state["last_count"] = len(results)
    state["updated_at"] = timestamp
    save_discord_review_state(state)


def build_discord_review_defaults(args: argparse.Namespace) -> dict:
    config = read_discord_review_config()
    batch_defaults = config.get("batch_defaults", {})
    destination = config.get("destination", {})
    credentials = config.get("credentials", {})
    return {
        "count": args.count if args.count is not None else int(batch_defaults.get("count", 3)),
        "recent_limit": args.recent_limit if args.recent_limit is not None else int(batch_defaults.get("recent_limit", 60)),
        "channel_id": args.discord_channel_id or destination.get("channel_id", ""),
        "token_env_var": args.discord_token_env_var or credentials.get("token_env_var", "DISCORD_BOT_TOKEN"),
        "image_caption": args.image_caption,
        "audio_caption": args.audio_caption,
    }


def run_send_discord_review(args: argparse.Namespace) -> int:
    defaults = build_discord_review_defaults(args)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    prepared, prep_meta = prepare_discord_review_batch(
        count=defaults["count"],
        recent_limit=defaults["recent_limit"],
        index_path=Path(args.index_path).expanduser(),
        cache_root=Path(args.cache_root).expanduser(),
        selection_state_path=DISCORD_REVIEW_RECENT_PATH,
    )
    if not prepared:
        raise SystemExit("No Discord review cards were prepared.")

    review_items = []
    for index, item in enumerate(prepared, start=1):
        entry = item["entry"]
        review_items.append({
            "index": index,
            "image_path": entry.image_path,
            "image_filename": entry.image_filename,
            "card_id": build_card_id(entry),
            "normalized_text": item["normalized_text"],
            "cache_id": item["cache_id"],
            "voice_ogg_path": item["voice_ogg_path"],
            "duration_seconds": item["duration_seconds"],
        })

    report = {
        "run_id": run_id,
        "transport": "discord",
        "mode": "daily_review_v1",
        "dry_run": bool(args.dry_run),
        "count": len(review_items),
        "recent_limit_used": defaults["recent_limit"],
        "selection_summary": prep_meta["selection_summary"],
        "skipped_candidates": prep_meta["skipped_candidates"],
        "channel_id": defaults["channel_id"] if defaults["channel_id"] else None,
        "started_at": now_iso(),
        "results": [],
    }

    if args.dry_run:
        for item in review_items:
            report["results"].append({
                **item,
                "status": "dry_run_ready",
            })
        report["completed_at"] = now_iso()
        save_json(DISCORD_REVIEW_RUNS_DIR / f"{run_id}.json", report)
        print(json.dumps(report, ensure_ascii=False, indent=2))
        return 0

    if not defaults["channel_id"]:
        raise SystemExit("Discord channel id is empty. Set --discord-channel-id or state/discord-review/config.json")
    token = read_discord_token(defaults["token_env_var"])

    for item in review_items:
        image_started = time.time()
        image_resp = discord_send_attachment(
            token,
            defaults["channel_id"],
            Path(item["image_path"]),
            content=defaults["image_caption"],
        )
        image_elapsed_ms = round((time.time() - image_started) * 1000)
        audio_started = time.time()
        audio_resp = discord_send_attachment(
            token,
            defaults["channel_id"],
            Path(item["voice_ogg_path"]),
            content=defaults["audio_caption"],
        )
        audio_elapsed_ms = round((time.time() - audio_started) * 1000)
        report["results"].append({
            **item,
            "status": "sent",
            "sent_at": now_iso(),
            "image_message_id": image_resp["id"],
            "audio_message_id": audio_resp["id"],
            "image_send_ms": image_elapsed_ms,
            "audio_send_ms": audio_elapsed_ms,
        })

    report["completed_at"] = now_iso()
    save_json(DISCORD_REVIEW_RUNS_DIR / f"{run_id}.json", report)
    update_discord_recent_history(
        report["results"],
        run_id=run_id,
        recent_limit=defaults["recent_limit"],
    )
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def save_guided_batch_run(run_id: str, data: dict) -> Path:
    path = GUIDED_BATCH_DIR / f"{run_id}.json"
    save_json(path, data)
    return path


def load_guided_batch_run(run_id: str) -> tuple[Path, dict]:
    path = GUIDED_BATCH_DIR / f"{run_id}.json"
    if not path.exists():
        raise RuntimeError(f"Guided batch run not found: {run_id}")
    return path, load_json(path)


def send_guided_batch_item(
    *,
    token: str,
    target: str,
    item: dict,
    image_caption: str | None,
    voice_caption: str | None,
    delivery_format: str,
    next_callback_key: str | None = None,
) -> dict:
    photo_resp = telegram_send_photo(
        token,
        target,
        Path(item["image_path"]),
        image_caption,
    )
    photo_message_id = photo_resp["result"]["message_id"]
    audio_resp = telegram_send_audio_delivery(
        token,
        target,
        Path(item["voice_ogg_path"]),
        float(item["duration_seconds"]),
        voice_caption,
        delivery_format,
        reply_to_message_id=photo_message_id,
        reply_markup=build_next_button_markup(next_callback_key) if next_callback_key else None,
    )
    return {
        "photo_message_id": photo_message_id,
        "audio_message_id": audio_resp["result"]["message_id"],
        "delivery_format": delivery_format,
    }


def run_single(args: argparse.Namespace) -> int:
    index_path = Path(args.index_path).expanduser()
    cache_root = Path(args.cache_root).expanduser()
    history_path = STATE_DIR / "history.jsonl"
    entries = load_entries(index_path)
    entry = resolve_entry(entries, args.image_ref)
    if entry.extraction_status != "success":
        raise SystemExit(f"Index entry not usable: {entry.image_filename} status={entry.extraction_status}")
    if not entry.extracted_french_text.strip():
        raise SystemExit(f"Index entry has no extracted French text: {entry.image_filename}")

    normalized_text = normalize_text(entry.extracted_french_text)
    cache_id, cache_dir, source_caf, voice_ogg, duration_seconds = generate_or_reuse_audio(entry, normalized_text, cache_root)

    result = {
        "image_path": entry.image_path,
        "image_filename": entry.image_filename,
        "card_id": build_card_id(entry),
        "normalized_text": normalized_text,
        "voice_name": VOICE_NAME,
        "rate": RATE,
        "cache_id": cache_id,
        "cache_dir": str(cache_dir),
        "source_caf_path": str(source_caf),
        "voice_ogg_path": str(voice_ogg),
        "duration_seconds": duration_seconds,
        "telegram": None,
    }

    telegram_result = None
    if args.send_telegram:
        token = read_telegram_token()
        target = args.telegram_target or read_default_target()
        telegram_result = {"target": target}
        if args.send_image:
            callback_key = build_callback_key("single", entry, 1)
            reply_markup = build_button_markup(callback_key) if args.with_button else None
            photo_resp = telegram_send_photo(
                token,
                target,
                Path(entry.image_path),
                args.image_caption,
                reply_markup=reply_markup,
            )
            telegram_result["photo_message_id"] = photo_resp["result"]["message_id"]
            if args.with_button:
                register_active_callback(callback_key, {
                    "registered_at": now_iso(),
                    "target": target,
                    "reply_to_message_id": photo_resp["result"]["message_id"],
                    "card_id": build_card_id(entry),
                    "image_filename": entry.image_filename,
                    "normalized_text": normalized_text,
                    "voice_ogg_path": str(voice_ogg),
                    "duration_seconds": duration_seconds,
                    "cache_id": cache_id,
                })
        audio_resp = telegram_send_audio_delivery(
            token,
            target,
            voice_ogg,
            duration_seconds,
            args.voice_caption,
            args.delivery_format,
        )
        telegram_result["delivery_format"] = args.delivery_format
        telegram_result["audio_message_id"] = audio_resp["result"]["message_id"]
        result["telegram"] = telegram_result

    append_jsonl(history_path, {
        "timestamp": now_iso(),
        "image_path": entry.image_path,
        "image_filename": entry.image_filename,
        "card_id": build_card_id(entry),
        "normalized_text": normalized_text,
        "cache_id": cache_id,
        "voice_ogg_path": str(voice_ogg),
        "duration_seconds": duration_seconds,
        "sent_telegram": bool(args.send_telegram),
        "telegram": telegram_result,
    })

    if args.print_json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        log(f"Resolved image: {entry.image_filename}")
        log(f"French text: {normalized_text}")
        log(f"Voice note: {voice_ogg}")
        log(f"Duration: {duration_seconds:.3f}s")
        if telegram_result:
            log(f"Telegram target: {telegram_result['target']}")
            if "photo_message_id" in telegram_result:
                log(f"Telegram photo message id: {telegram_result['photo_message_id']}")
            log(f"Telegram {telegram_result['delivery_format']} message id: {telegram_result['audio_message_id']}")
    return 0


def run_send_button_batch(args: argparse.Namespace) -> int:
    config = load_json(AUTOMATION_CONFIG)
    recent_limit = int(args.recent_limit or config.get("recent_limit", 60))
    target = args.telegram_target or read_default_target()
    token = read_telegram_token()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    results: list[dict] = []
    prepared = prepare_batch_cards(
        count=args.count,
        recent_limit=recent_limit,
        index_path=Path(args.index_path).expanduser(),
        cache_root=Path(args.cache_root).expanduser(),
        selection_state_path=AUTOMATION_STATE,
    )

    for index, item in enumerate(prepared, start=1):
        entry = item["entry"]
        callback_key = build_callback_key(run_id, entry, index)
        photo_resp = telegram_send_photo(
            token,
            target,
            Path(entry.image_path),
            args.image_caption,
            reply_markup=build_button_markup(callback_key),
        )
        result = {
            "index": index,
            "image_path": entry.image_path,
            "image_filename": entry.image_filename,
            "card_id": build_card_id(entry),
            "callback_key": callback_key,
            "normalized_text": item["normalized_text"],
            "cache_id": item["cache_id"],
            "cache_dir": item["cache_dir"],
            "source_caf_path": item["source_caf_path"],
            "voice_ogg_path": item["voice_ogg_path"],
            "duration_seconds": item["duration_seconds"],
            "photo_message_id": photo_resp["result"]["message_id"],
            "sent_at": now_iso(),
        }
        results.append(result)
        register_active_callback(callback_key, {
            "registered_at": now_iso(),
            "run_id": run_id,
            "target": target,
            "reply_to_message_id": photo_resp["result"]["message_id"],
            "card_id": result["card_id"],
            "image_filename": entry.image_filename,
            "normalized_text": item["normalized_text"],
            "voice_ogg_path": item["voice_ogg_path"],
            "duration_seconds": item["duration_seconds"],
            "cache_id": item["cache_id"],
        })
        append_jsonl(STATE_DIR / "button-batch-history.jsonl", {
            "timestamp": now_iso(),
            "run_id": run_id,
            "event": "send_button_card",
            **result,
        })

    if not results:
        raise SystemExit("No test cards were sent.")

    report = {
        "run_id": run_id,
        "sent_count": len(results),
        "target": target,
        "recent_limit_used": recent_limit,
        "audio_pregenerated": True,
        "report_created_at": now_iso(),
        "results": results,
    }
    save_json(CALLBACK_BATCH_DIR / f"{run_id}.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_send_sequential_batch(args: argparse.Namespace) -> int:
    config = load_json(AUTOMATION_CONFIG)
    recent_limit = int(args.recent_limit or config.get("recent_limit", 60))
    target = args.telegram_target or read_default_target()
    token = read_telegram_token()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    prepared = prepare_batch_cards(
        count=args.count,
        recent_limit=recent_limit,
        index_path=Path(args.index_path).expanduser(),
        cache_root=Path(args.cache_root).expanduser(),
        selection_state_path=AUTOMATION_STATE,
    )
    results: list[dict] = []

    for index, item in enumerate(prepared, start=1):
        entry = item["entry"]
        photo_resp = telegram_send_photo(
            token,
            target,
            Path(entry.image_path),
            args.image_caption,
        )
        photo_message_id = photo_resp["result"]["message_id"]
        audio_resp = telegram_send_audio_delivery(
            token,
            target,
            Path(item["voice_ogg_path"]),
            item["duration_seconds"],
            args.voice_caption,
            args.delivery_format,
            reply_to_message_id=photo_message_id,
        )
        result = {
            "index": index,
            "image_path": entry.image_path,
            "image_filename": entry.image_filename,
            "card_id": build_card_id(entry),
            "normalized_text": item["normalized_text"],
            "cache_id": item["cache_id"],
            "cache_dir": item["cache_dir"],
            "source_caf_path": item["source_caf_path"],
            "voice_ogg_path": item["voice_ogg_path"],
            "duration_seconds": item["duration_seconds"],
            "delivery_format": args.delivery_format,
            "photo_message_id": photo_message_id,
            "audio_message_id": audio_resp["result"]["message_id"],
            "sent_at": now_iso(),
        }
        results.append(result)
        append_jsonl(STATE_DIR / "sequential-batch-history.jsonl", {
            "timestamp": now_iso(),
            "run_id": run_id,
            "event": "send_sequential_card_and_voice",
            **result,
        })

    if not results:
        raise SystemExit("No sequential test cards were sent.")

    report = {
        "run_id": run_id,
        "sent_count": len(results),
        "target": target,
        "recent_limit_used": recent_limit,
        "delivery_mode": "sequential_photo_then_voice",
        "delivery_format": args.delivery_format,
        "report_created_at": now_iso(),
        "results": results,
    }
    save_json(SEQUENTIAL_BATCH_DIR / f"{run_id}.json", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_send_guided_batch(args: argparse.Namespace) -> int:
    config = load_json(AUTOMATION_CONFIG)
    recent_limit = int(args.recent_limit or config.get("recent_limit", 60))
    target = args.telegram_target or read_default_target()
    token = read_telegram_token()
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S")
    prepared = prepare_batch_cards(
        count=args.count,
        recent_limit=recent_limit,
        index_path=Path(args.index_path).expanduser(),
        cache_root=Path(args.cache_root).expanduser(),
        selection_state_path=AUTOMATION_STATE,
    )
    if not prepared:
        raise SystemExit("No guided test cards were prepared.")

    items: list[dict] = []
    for index, item in enumerate(prepared, start=1):
        entry = item["entry"]
        items.append({
            "index": index,
            "image_path": entry.image_path,
            "image_filename": entry.image_filename,
            "card_id": build_card_id(entry),
            "normalized_text": item["normalized_text"],
            "cache_id": item["cache_id"],
            "cache_dir": item["cache_dir"],
            "source_caf_path": item["source_caf_path"],
            "voice_ogg_path": item["voice_ogg_path"],
            "duration_seconds": item["duration_seconds"],
        })

    report = {
        "run_id": run_id,
        "sent_count": len(items),
        "target": target,
        "recent_limit_used": recent_limit,
        "delivery_mode": "guided_one_group_at_a_time",
        "delivery_format": args.delivery_format,
        "image_caption": args.image_caption,
        "voice_caption": args.voice_caption,
        "report_created_at": now_iso(),
        "items": items,
        "sent_results": [],
        "next_index_to_send": 1,
        "completed_at": None,
    }
    save_guided_batch_run(run_id, report)

    next_callback_key = build_next_callback_key(run_id, 2) if len(items) > 1 else None
    send_result = send_guided_batch_item(
        token=token,
        target=target,
        item=items[0],
        image_caption=args.image_caption,
        voice_caption=args.voice_caption,
        delivery_format=args.delivery_format,
        next_callback_key=next_callback_key,
    )
    first_result = {
        **items[0],
        **send_result,
        "sent_at": now_iso(),
        "next_callback_key": next_callback_key,
    }
    report["sent_results"].append(first_result)
    report["next_index_to_send"] = 2
    if len(items) == 1:
        report["completed_at"] = now_iso()
    save_guided_batch_run(run_id, report)

    if next_callback_key:
        register_active_callback(next_callback_key, {
            "registered_at": now_iso(),
            "action": "guided_next",
            "run_id": run_id,
            "target": target,
            "next_index": 2,
        })

    append_jsonl(STATE_DIR / "guided-batch-history.jsonl", {
        "timestamp": now_iso(),
        "run_id": run_id,
        "event": "send_guided_batch_item",
        **first_result,
    })
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


def run_callback_listener(args: argparse.Namespace) -> int:
    token = read_telegram_token()
    target = args.telegram_target or read_default_target()
    index_path = Path(args.index_path).expanduser()
    cache_root = Path(args.cache_root).expanduser()
    entries = load_entries(index_path)
    state = load_json_default(CALLBACK_STATE_PATH, {"last_update_id": None, "processed_callbacks": []})
    processed = set(state.get("processed_callbacks", [])[-200:])
    offset = state.get("last_update_id")
    started_monotonic = time.monotonic()
    idle_polls = 0
    log(f"Callback listener started for target {target}")

    while True:
        if args.max_runtime_seconds and (time.monotonic() - started_monotonic) >= args.max_runtime_seconds:
            log("Callback listener reached max runtime; exiting.")
            break

        updates = telegram_get_updates(
            token,
            offset=offset,
            timeout_seconds=args.poll_timeout_seconds,
            allowed_updates=["callback_query"],
        )["result"]
        if not updates:
            idle_polls += 1
            if args.max_idle_polls and idle_polls >= args.max_idle_polls:
                log("Callback listener reached idle poll limit; exiting.")
                break
            continue

        idle_polls = 0
        for update in updates:
            offset = int(update["update_id"]) + 1
            callback = update.get("callback_query")
            if not callback:
                continue
            callback_id = callback["id"]
            if callback_id in processed:
                continue
            processed.add(callback_id)

            message = callback.get("message") or {}
            chat = message.get("chat") or {}
            chat_id = str(chat.get("id", ""))
            message_id = int(message.get("message_id", 0) or 0)
            data = callback.get("data", "")

            if data.startswith(CALLBACK_PREFIX):
                try:
                    resolved = resolve_active_callback(data)
                    if resolved and resolved.get("action") == "guided_next":
                        run_id = str(resolved["run_id"])
                        next_index = int(resolved["next_index"])
                        batch_path, batch = load_guided_batch_run(run_id)
                        items = batch["items"]
                        if next_index < 1 or next_index > len(items):
                            raise RuntimeError(f"Invalid guided next index {next_index} for run {run_id}")
                        item = items[next_index - 1]
                        following_index = next_index + 1
                        next_callback_key = build_next_callback_key(run_id, following_index) if following_index <= len(items) else None
                        telegram_answer_callback_query(token, callback_id, "正在準備下一張")
                        send_result = send_guided_batch_item(
                            token=token,
                            target=chat_id or str(resolved["target"]),
                            item=item,
                            image_caption=str(batch["image_caption"]),
                            voice_caption=str(batch["voice_caption"]),
                            delivery_format=str(batch["delivery_format"]),
                            next_callback_key=next_callback_key,
                        )
                        sent_result = {
                            **item,
                            **send_result,
                            "sent_at": now_iso(),
                            "next_callback_key": next_callback_key,
                        }
                        batch.setdefault("sent_results", []).append(sent_result)
                        batch["next_index_to_send"] = following_index
                        if following_index > len(items):
                            batch["completed_at"] = now_iso()
                        save_json(batch_path, batch)
                        if next_callback_key:
                            register_active_callback(next_callback_key, {
                                "registered_at": now_iso(),
                                "action": "guided_next",
                                "run_id": run_id,
                                "target": chat_id or str(resolved["target"]),
                                "next_index": following_index,
                            })
                        append_jsonl(STATE_DIR / "guided-batch-history.jsonl", {
                            "timestamp": now_iso(),
                            "run_id": run_id,
                            "event": "send_guided_batch_item_from_callback",
                            "callback_id": callback_id,
                            **sent_result,
                        })
                        log(f"Sent guided batch item {next_index} for run {run_id}")
                        continue
                    if resolved:
                        card_id = str(resolved["card_id"])
                        image_filename = str(resolved["image_filename"])
                        voice_ogg = Path(str(resolved["voice_ogg_path"]))
                        duration_seconds = float(resolved["duration_seconds"])
                        reply_to_message_id = int(resolved.get("reply_to_message_id", 0) or 0) or message_id or None
                    else:
                        card_id = data.removeprefix(CALLBACK_PREFIX).split(":")[-1]
                        entry = resolve_entry_from_card_id(entries, card_id)
                        normalized_text = normalize_text(entry.extracted_french_text)
                        _, _, _, voice_ogg, duration_seconds = generate_or_reuse_audio(entry, normalized_text, cache_root)
                        image_filename = entry.image_filename
                        reply_to_message_id = message_id or None
                    telegram_answer_callback_query(token, callback_id, "正在準備音檔")
                    audio_resp = telegram_send_audio_delivery(
                        token,
                        chat_id or target,
                        voice_ogg,
                        duration_seconds,
                        args.voice_caption,
                        args.delivery_format,
                        reply_to_message_id=reply_to_message_id,
                    )
                    append_jsonl(STATE_DIR / "callback-events.jsonl", {
                        "timestamp": now_iso(),
                        "event": "voice_sent_from_callback",
                        "callback_id": callback_id,
                        "callback_key": data,
                        "card_id": card_id,
                        "image_filename": image_filename,
                        "chat_id": chat_id,
                        "reply_to_message_id": reply_to_message_id,
                        "delivery_format": args.delivery_format,
                        "audio_message_id": audio_resp["result"]["message_id"],
                        "used_active_callback_state": bool(resolved),
                    })
                    log(f"Sent {args.delivery_format} for {card_id} replying to message {message_id}")
                except Exception as exc:  # noqa: BLE001
                    telegram_answer_callback_query(token, callback_id, "音檔生成失敗")
                    append_jsonl(STATE_DIR / "callback-events.jsonl", {
                        "timestamp": now_iso(),
                        "event": "callback_error",
                        "callback_id": callback_id,
                        "data": data,
                        "error": str(exc),
                    })
                    log(f"Callback error for {data}: {exc}", error=True)
            else:
                telegram_answer_callback_query(token, callback_id, "未知按鈕")

        state = {
            "last_update_id": offset,
            "processed_callbacks": list(processed)[-200:],
            "updated_at": now_iso(),
        }
        save_json(CALLBACK_STATE_PATH, state)

    save_json(CALLBACK_STATE_PATH, {
        "last_update_id": offset,
        "processed_callbacks": list(processed)[-200:],
        "updated_at": now_iso(),
    })
    return 0


def parse_callback_text(raw_text: str) -> str:
    text = raw_text.strip()
    if text.startswith("callback_data:"):
        text = text.split(":", 1)[1].strip()
    if not text.startswith(CALLBACK_PREFIX):
        raise SystemExit(f"Unsupported callback text: {raw_text}")
    return text


def run_handle_callback_text(args: argparse.Namespace) -> int:
    callback_key = parse_callback_text(args.callback_text)
    token = read_telegram_token()
    resolved = resolve_active_callback(callback_key)
    reply_to_message_id = None

    if resolved:
        if resolved.get("action") == "guided_next":
            run_id = str(resolved["run_id"])
            next_index = int(resolved["next_index"])
            batch_path, batch = load_guided_batch_run(run_id)
            items = batch["items"]
            if next_index < 1 or next_index > len(items):
                raise SystemExit(f"Invalid guided next index {next_index} for run {run_id}")
            item = items[next_index - 1]
            following_index = next_index + 1
            target = args.telegram_target or str(resolved["target"])
            next_callback_key = build_next_callback_key(run_id, following_index) if following_index <= len(items) else None
            send_result = send_guided_batch_item(
                token=token,
                target=target,
                item=item,
                image_caption=str(batch["image_caption"]),
                voice_caption=str(batch["voice_caption"]),
                delivery_format=str(batch["delivery_format"]),
                next_callback_key=next_callback_key,
            )
            result = {
                "callback_key": callback_key,
                "action": "guided_next",
                "run_id": run_id,
                "target": target,
                "index": next_index,
                "image_filename": item["image_filename"],
                "card_id": item["card_id"],
                "delivery_format": batch["delivery_format"],
                **send_result,
                "next_callback_key": next_callback_key,
                "used_active_callback_state": True,
            }
            batch.setdefault("sent_results", []).append({
                **item,
                **send_result,
                "sent_at": now_iso(),
                "next_callback_key": next_callback_key,
            })
            batch["next_index_to_send"] = following_index
            if following_index > len(items):
                batch["completed_at"] = now_iso()
            save_json(batch_path, batch)
            if next_callback_key:
                register_active_callback(next_callback_key, {
                    "registered_at": now_iso(),
                    "action": "guided_next",
                    "run_id": run_id,
                    "target": target,
                    "next_index": following_index,
                })
            append_jsonl(STATE_DIR / "guided-batch-history.jsonl", {
                "timestamp": now_iso(),
                "run_id": run_id,
                "event": "send_guided_batch_item_from_callback_text",
                **result,
            })
            print(json.dumps(result, ensure_ascii=False, indent=2))
            return 0
        target = args.telegram_target or str(resolved["target"])
        card_id = str(resolved["card_id"])
        image_filename = str(resolved["image_filename"])
        normalized_text = str(resolved["normalized_text"])
        voice_ogg = Path(str(resolved["voice_ogg_path"]))
        duration_seconds = float(resolved["duration_seconds"])
        cache_dir = str(voice_ogg.parent)
        source_caf = str(voice_ogg.parent / "source.caf")
        reply_to_message_id = int(resolved.get("reply_to_message_id", 0) or 0) or None
    else:
        entries = load_entries(Path(args.index_path).expanduser())
        tail = callback_key.removeprefix(CALLBACK_PREFIX)
        card_id = tail.split(":")[-1]
        entry = resolve_entry_from_card_id(entries, card_id)
        normalized_text = normalize_text(entry.extracted_french_text)
        _, cache_dir_path, source_caf_path, voice_ogg, duration_seconds = generate_or_reuse_audio(
            entry,
            normalized_text,
            Path(args.cache_root).expanduser(),
        )
        target = args.telegram_target or read_default_target()
        image_filename = entry.image_filename
        cache_dir = str(cache_dir_path)
        source_caf = str(source_caf_path)

    audio_resp = telegram_send_audio_delivery(
        token,
        target,
        voice_ogg,
        duration_seconds,
        args.voice_caption,
        args.delivery_format,
        reply_to_message_id=reply_to_message_id,
    )
    result = {
        "callback_key": callback_key,
        "target": target,
        "reply_to_message_id": reply_to_message_id,
        "card_id": card_id,
        "image_filename": image_filename,
        "normalized_text": normalized_text,
        "cache_dir": cache_dir,
        "source_caf_path": source_caf,
        "voice_ogg_path": str(voice_ogg),
        "duration_seconds": duration_seconds,
        "delivery_format": args.delivery_format,
        "audio_message_id": audio_resp["result"]["message_id"],
        "used_active_callback_state": bool(resolved),
    }
    append_jsonl(STATE_DIR / "callback-events.jsonl", {
        "timestamp": now_iso(),
        "event": "voice_sent_from_callback_text",
        **result,
    })
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="French Learning voice wrapper prototype.")
    subparsers = parser.add_subparsers(dest="command")

    single = subparsers.add_parser("single", help="Generate or send one card voice note.")
    single.add_argument("image_ref", help="Absolute image path, image filename, or numeric image id.")
    single.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    single.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    single.add_argument("--send-telegram", action="store_true", help="Send the generated voice note to Telegram.")
    single.add_argument("--send-image", action="store_true", help="Send the source image to Telegram before the voice note.")
    single.add_argument("--with-button", action="store_true", help="Attach a 🔊 inline button when sending the image.")
    single.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    single.add_argument("--voice-caption", default="French Learning voice prototype", help="Caption for the Telegram audio send.")
    single.add_argument("--delivery-format", choices=["voice", "document"], default="voice", help="Telegram delivery type for the generated audio.")
    single.add_argument("--image-caption", default="French Learning test card", help="Caption for the Telegram image send.")
    single.add_argument("--print-json", action="store_true", help="Print final result as JSON.")
    single.set_defaults(func=run_single)

    batch = subparsers.add_parser("send-button-batch", help="Send random cards with inline 🔊 buttons.")
    batch.add_argument("--count", type=int, default=3, help="How many cards to send.")
    batch.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    batch.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    batch.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    batch.add_argument("--recent-limit", type=int, help="Override recent-limit exclusion.")
    batch.add_argument("--image-caption", default="法語複習", help="Caption for the Telegram image send.")
    batch.set_defaults(func=run_send_button_batch)

    sequential = subparsers.add_parser("send-sequential-batch", help="Send random cards, then immediately send the matching voice note for each one.")
    sequential.add_argument("--count", type=int, default=3, help="How many cards to send.")
    sequential.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    sequential.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    sequential.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    sequential.add_argument("--recent-limit", type=int, help="Override recent-limit exclusion.")
    sequential.add_argument("--image-caption", default="法語複習", help="Caption for the Telegram image send.")
    sequential.add_argument("--voice-caption", default="French Learning voice reply", help="Caption for the Telegram audio send.")
    sequential.add_argument("--delivery-format", choices=["voice", "document"], default="voice", help="Telegram delivery type for each generated audio.")
    sequential.set_defaults(func=run_send_sequential_batch)

    discord = subparsers.add_parser("send-discord-review", help="Send one manual Discord Daily Review batch using cached `.ogg` audio only.")
    discord.add_argument("--count", type=int, help="How many cards to send. Defaults to Discord review config or 3.")
    discord.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    discord.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    discord.add_argument("--recent-limit", type=int, help="Override recent-limit exclusion.")
    discord.add_argument("--discord-channel-id", help="Discord channel id override.")
    discord.add_argument("--discord-token-env-var", help="Environment variable that stores the Discord bot token.")
    discord.add_argument("--image-caption", default="法語複習", help="Text to send with each image message.")
    discord.add_argument("--audio-caption", default="", help="Text to send with each audio message.")
    discord.add_argument("--dry-run", action="store_true", help="Prepare the batch and write a run log without sending to Discord.")
    discord.set_defaults(func=run_send_discord_review)

    guided = subparsers.add_parser("send-guided-batch", help="Send one card+audio pair now and let the user request the next pair with an inline button.")
    guided.add_argument("--count", type=int, default=3, help="How many cards to prepare.")
    guided.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    guided.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    guided.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    guided.add_argument("--recent-limit", type=int, help="Override recent-limit exclusion.")
    guided.add_argument("--image-caption", default="法語複習", help="Caption for the Telegram image send.")
    guided.add_argument("--voice-caption", default="French Learning voice reply", help="Caption for the Telegram audio send.")
    guided.add_argument("--delivery-format", choices=["voice", "document"], default="voice", help="Telegram delivery type for each generated audio.")
    guided.set_defaults(func=run_send_guided_batch)

    listener = subparsers.add_parser("listen-callbacks", help="Listen for 🔊 button callbacks and reply with voice.")
    listener.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    listener.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    listener.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    listener.add_argument("--voice-caption", default="French Learning voice reply", help="Caption for callback audio replies.")
    listener.add_argument("--delivery-format", choices=["voice", "document"], default="voice", help="Telegram delivery type for callback audio replies.")
    listener.add_argument("--poll-timeout-seconds", type=int, default=20, help="Telegram long-poll timeout.")
    listener.add_argument("--max-runtime-seconds", type=int, default=1800, help="Maximum listener runtime.")
    listener.add_argument("--max-idle-polls", type=int, default=90, help="Stop after this many empty polls.")
    listener.set_defaults(func=run_callback_listener)

    callback = subparsers.add_parser("handle-callback-text", help="Turn Telegram callback_data text into one voice send.")
    callback.add_argument("callback_text", help='Raw callback text, for example "callback_data: frread:20260613T080000:1:ff-123".')
    callback.add_argument("--index-path", default=str(INDEX_PATH), help="OCR index JSONL path.")
    callback.add_argument("--cache-root", default=str(CACHE_ROOT), help="Audio cache root.")
    callback.add_argument("--telegram-target", help="Telegram target override. Defaults to automation config target.")
    callback.add_argument("--voice-caption", default="French Learning voice reply", help="Caption for the callback audio reply.")
    callback.add_argument("--delivery-format", choices=["voice", "document"], default="voice", help="Telegram delivery type for the callback audio reply.")
    callback.set_defaults(func=run_handle_callback_text)

    return parser

def rewrite_legacy_argv(argv: list[str]) -> list[str]:
    if not argv:
        raise SystemExit("No command provided.")
    first = argv[0]
    if first in {"single", "send-button-batch", "send-sequential-batch", "send-discord-review", "send-guided-batch", "listen-callbacks", "handle-callback-text", "-h", "--help"}:
        return argv
    return ["single", *argv]


def main(argv: list[str]) -> int:
    parser = build_parser()
    args = parser.parse_args(rewrite_legacy_argv(argv))
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
