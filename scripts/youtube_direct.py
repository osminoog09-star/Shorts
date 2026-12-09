#!/usr/bin/env python3
"""Safe, per-channel YouTube uploader for reviewed M1lash videos.

No background process. 'check' never uploads; 'reserve' persists a guard before
'send'. Only the GitHub Actions workflow should run 'send' after reservation.

Review flow (decision of the owner, 30.10.2026): a manifest WITHOUT publish_at is uploaded
as a plain PRIVATE video for Denis to watch. After his "ok" the agent adds publish_at to the
manifest and runs 'schedule', which only sets the release time of the already uploaded video.
"""
import argparse
import datetime as dt
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

import requests

ROOT = Path(__file__).resolve().parents[1]
QUEUE = ROOT / "publishing" / "queue"
CHANNELS = ROOT / "publishing" / "channels.json"
RECEIPTS = ROOT / "publishing" / "receipts"
TZ = ZoneInfo("Europe/Tallinn")
API = "https://www.googleapis.com/youtube/v3"
RU_ID = "UC919eyHbOIgjsnH8z70pmZw"


def load_json(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def atomic_json(path, obj):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(".tmp")
    temp.write_text(json.dumps(obj, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    temp.replace(path)


def manifest_path(value):
    path = (ROOT / value).resolve()
    if path.parent != QUEUE.resolve() or not re.fullmatch(r"[a-zA-Z0-9_-]+\.json", path.name):
        raise ValueError("Manifest must be a file directly under publishing/queue/*.json")
    if not path.is_file():
        raise ValueError("Manifest not found")
    return path


def receipt_path(path):
    return RECEIPTS / path.name


def event_time(value):
    instant = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    if instant.tzinfo is None or instant.utcoffset() is None:
        raise ValueError("publish_at must include an explicit UTC offset (Europe/Tallinn)")
    local = instant.astimezone(TZ)
    if local.utcoffset() != instant.utcoffset():
        raise ValueError("publish_at offset must match Tallinn daylight-saving time")
    return instant.astimezone(dt.timezone.utc)


def validate(data, channel_map, check_future=True):
    if not isinstance(data, dict):
        raise ValueError("Manifest must be an object")
    lang = data.get("channel")
    if lang not in ("ru", "en"):
        raise ValueError("channel must be ru or en")
    ids = [v for v in channel_map.values() if v]
    if len(ids) != len(set(ids)):
        raise ValueError("RU and EN must use different YouTube channel IDs")
    channel_id = channel_map.get(lang)
    if not isinstance(channel_id, str) or not re.fullmatch(r"UC[A-Za-z0-9_-]{22}", channel_id):
        raise ValueError("YouTube channel ID not configured for " + lang)
    if lang == "ru" and channel_id != RU_ID:
        raise ValueError("RU channel differs from connected M1lash channel")
    source = data.get("source", {})
    if source.get("type") == "repo":
        relative = source.get("path", "")
        relative_path = Path(relative)
        if (not isinstance(relative, str) or relative_path.is_absolute()
                or ".." in relative_path.parts or relative_path.suffix.lower() != ".mp4"
                or not (relative.startswith("videos/") or relative.startswith("longform/"))):
            raise ValueError("Invalid repository MP4 path")
        file_path = (ROOT / relative).resolve()
        if not file_path.is_relative_to(ROOT) or not file_path.is_file():
            raise ValueError("Source MP4 absent from checkout")
    elif source.get("type") == "release":
        for field in ("tag", "asset"):
            value = source.get(field, "")
            if not isinstance(value, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,180}", value):
                raise ValueError("Invalid release " + field)
        if not source["asset"].lower().endswith(".mp4"):
            raise ValueError("Release asset must be an MP4")
    elif source.get("type") == "uploaded":
        # Recovery of a confirmed existing private upload; never a new upload source.
        if not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(source.get("video_id", ""))):
            raise ValueError("Existing upload requires a valid video_id")
        if not re.fullmatch(r"[a-f0-9]{64}", str(source.get("sha256", ""))):
            raise ValueError("Existing upload requires the reviewed MP4 SHA-256")
    else:
        raise ValueError("Source must be repo, release or an existing uploaded video")
    digest = source.get("sha256")
    if digest is not None and (not isinstance(digest, str) or not re.fullmatch(r"[a-fA-F0-9]{64}", digest)):
        raise ValueError("sha256 must be 64 hex digits")
    meta = data.get("metadata", {})
    if not isinstance(meta, dict):
        raise ValueError("metadata must be an object")
    title = meta.get("title", "")
    description = meta.get("description", "")
    if not isinstance(title, str) or not 1 <= len(title.strip()) <= 100:
        raise ValueError("Video title must be 1..100 characters")
    if not isinstance(description, str) or len(description) > 5000:
        raise ValueError("Description too long or invalid")
    if meta.get("type") not in ("short", "long"):
        raise ValueError("metadata.type must be short or long")
    if not isinstance(meta.get("made_for_kids"), bool):
        raise ValueError("made_for_kids must be explicitly true or false")
    if not isinstance(meta.get("contains_synthetic_media"), bool):
        raise ValueError("contains_synthetic_media must be explicitly true or false")
    tags = meta.get("tags", [])
    if not isinstance(tags, list) or len(tags) > 30 or any(not isinstance(t, str) or len(t) > 80 for t in tags):
        raise ValueError("tags must be up to 30 short strings")
    category = str(meta.get("category_id", "24"))
    if not category.isdigit():
        raise ValueError("category_id must be numeric")
    if not data.get("publish_at"):
        return lang, channel_id, None  # review upload: private, no release time yet
    publish_at = event_time(data["publish_at"])
    if check_future and publish_at < dt.datetime.now(dt.timezone.utc) + dt.timedelta(minutes=45):
        raise ValueError("Publishing requires at least 45 minutes of lead time")
    return lang, channel_id, publish_at


def validate_queue(current_path, current, channel_map):
    channel, _, when = validate(current, channel_map)
    if when is None:
        return
    today = when.astimezone(TZ).date()
    shorts = []
    others = {p.stem: load_json(p) for p in QUEUE.glob("*.json") if p.resolve() != current_path.resolve()}
    ledger_path = ROOT / "publishing/schedule_requests.json"
    if ledger_path.is_file():
        for key, request in load_json(ledger_path).get("requests", {}).items():
            if key != current_path.stem and request.get("at"):
                others[key] = {"channel": request.get("channel", "ru"), "publish_at": request["at"],
                               "metadata": {"type": request.get("kind", "short")}}
    for other in others.values():
        if other.get("channel") != channel or not other.get("publish_at"):
            continue
        other_when = event_time(other["publish_at"])
        if abs((other_when - when).total_seconds()) < 60:
            raise ValueError("Collision: another queued video has the same publication time")
        if other.get("metadata", {}).get("type") == "short" and other_when.astimezone(TZ).date() == today:
            shorts.append(other_when)
    if current.get("metadata", {}).get("type") == "short":
        if len(shorts) >= 2:
            raise ValueError("No more than two Shorts per day on this channel (AGENTS §5, 04.11)")
        if any(abs((other - when).total_seconds()) < 4 * 3600 for other in shorts):
            raise ValueError("Shorts on same channel must be at least four hours apart (AGENTS §5)")


def token_for(lang):
    client_id = os.environ.get("YOUTUBE_OAUTH_CLIENT_ID") or os.environ.get("YT_CLIENT_ID")
    client_secret = os.environ.get("YOUTUBE_OAUTH_CLIENT_SECRET") or os.environ.get("YT_CLIENT_SECRET")
    refresh = os.environ.get("YOUTUBE_REFRESH_TOKEN_" + lang.upper())
    if lang != "ru" and os.environ.get("YOUTUBE_OAUTH_PC_CLIENT_ID"):
        # EN/lab tokens were issued to the PC (Desktop) client by scripts/pc/youtube_connect.py
        client_id = os.environ["YOUTUBE_OAUTH_PC_CLIENT_ID"]
        client_secret = os.environ.get("YOUTUBE_OAUTH_PC_CLIENT_SECRET")
    if lang == "ru":
        refresh = refresh or os.environ.get("YT_REFRESH_TOKEN")
    if not all((client_id, client_secret, refresh)):
        raise RuntimeError("YouTube OAuth secrets are missing for " + lang + "; see publishing/README.md")
    response = requests.post("https://oauth2.googleapis.com/token",
                             data={"client_id": client_id, "client_secret": client_secret,
                                   "refresh_token": refresh, "grant_type": "refresh_token"}, timeout=40)
    if not response.ok:
        raise RuntimeError("OAuth token refresh failed (HTTP %s)" % response.status_code)
    return response.json()["access_token"]


def verify_channel(token, channel_id):
    response = requests.get(API + "/channels",
                            params={"part": "id,snippet", "mine": "true"},
                            headers={"Authorization": "Bearer " + token}, timeout=40)
    if not response.ok:
        raise RuntimeError("YouTube channel verification failed (HTTP %s)" % response.status_code)
    items = response.json().get("items", [])
    if channel_id not in {item.get("id") for item in items}:
        raise RuntimeError("OAuth token belongs to the wrong YouTube channel; upload blocked")


def youtube_upload(video_path, data, publish_at, token):
    video_path = Path(video_path)
    if not video_path.is_file() or video_path.suffix.lower() != ".mp4" or video_path.stat().st_size < 1000:
        raise ValueError("MP4 file missing or empty")
    expected_sha = data["source"].get("sha256")
    if expected_sha:
        sha = hashlib.sha256()
        with video_path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(4 * 1024 * 1024), b""):
                sha.update(chunk)
        if sha.hexdigest().lower() != expected_sha.lower():
            raise ValueError("MP4 SHA-256 mismatch; refusing upload")
    meta = data["metadata"]
    payload = {
        "snippet": {
            "title": meta["title"], "description": meta["description"],
            "tags": meta.get("tags", []), "categoryId": str(meta.get("category_id", "24")),
            "defaultLanguage": data["channel"]
        },
        "status": {
            "privacyStatus": "private",
            "selfDeclaredMadeForKids": meta["made_for_kids"],
            "containsSyntheticMedia": meta["contains_synthetic_media"]
        }
    }
    if publish_at is not None:
        payload["status"]["publishAt"] = publish_at.isoformat().replace("+00:00", "Z")
    size = video_path.stat().st_size
    response = requests.post("https://www.googleapis.com/upload/youtube/v3/videos",
        params={"uploadType": "resumable", "part": "snippet,status"},
        headers={"Authorization": "Bearer " + token, "X-Upload-Content-Length": str(size),
                 "X-Upload-Content-Type": "video/mp4"},
        json=payload, timeout=60)
    if response.status_code not in (200, 201) or "Location" not in response.headers:
        raise RuntimeError("YouTube initialization failed (HTTP %s); do not auto-retry" % response.status_code)
    session = response.headers["Location"]
    parsed = urlparse(session)
    if parsed.scheme != "https" or parsed.hostname not in ("www.googleapis.com", "youtube.googleapis.com"):
        raise RuntimeError("Invalid YouTube resumable session host")
    with video_path.open("rb") as stream:
        uploaded = requests.put(session, data=stream,
                                headers={"Content-Length": str(size), "Content-Type": "video/mp4"},
                                timeout=1200, allow_redirects=False)
    if not uploaded.ok:
        raise RuntimeError("YouTube upload outcome uncertain (HTTP %s): inspect channel before retry" % uploaded.status_code)
    result = uploaded.json()
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", str(result.get("id", ""))):
        raise RuntimeError("YouTube returned no valid video ID; inspect channel before retry")
    return result["id"]


def youtube_schedule(video_id, data, publish_at, token):
    """Set the release time of an already uploaded private video (status part only)."""
    meta = data["metadata"]
    body = {"id": video_id, "status": {
        "privacyStatus": "private",
        "publishAt": publish_at.isoformat().replace("+00:00", "Z"),
        "selfDeclaredMadeForKids": meta["made_for_kids"],
        "containsSyntheticMedia": meta["contains_synthetic_media"]}}
    response = requests.put(API + "/videos", params={"part": "status"},
                            headers={"Authorization": "Bearer " + token}, json=body, timeout=60)
    if not response.ok:
        raise RuntimeError("YouTube schedule update failed (HTTP %s): %s" % (response.status_code, response.text[:400]))
    got = response.json().get("status", {}).get("publishAt")
    if not got:
        raise RuntimeError("YouTube did not confirm publishAt; check Studio")
    # A queued dispatch or a successful PUT alone is not a confirmed schedule.
    confirmed = None
    status = {}
    for attempt in range(4):
        if attempt:
            time.sleep(2 ** (attempt - 1))  # Retry READ only; never repeat the PUT.
        check = requests.get(API + "/videos", params={"part": "status", "id": video_id},
                             headers={"Authorization": "Bearer " + token, "Cache-Control": "no-cache"}, timeout=40)
        if not check.ok:
            continue
        items = check.json().get("items", [])
        status = items[0].get("status", {}) if len(items) == 1 and items[0].get("id") == video_id else {}
        confirmed = status.get("publishAt")
        if (status.get("privacyStatus") == "private" and confirmed
                and dt.datetime.fromisoformat(confirmed.replace("Z", "+00:00")) == publish_at):
            return confirmed
    raise RuntimeError("YouTube schedule readback differs from owner-selected time (publishAt=%s, privacy=%s); inspect Studio" %
                       (confirmed, status.get("privacyStatus")))


def youtube_delete(file, data, confirm_id):
    """Удаление ролика с канала — ТОЛЬКО по прямому решению Дениса (AGENTS §1, исключение с датой).
    Защита: ID в квитанции = подтверждённый ID, ролик принадлежит нашему каналу и он НЕ публичный."""
    receipt = receipt_path(file)
    if not receipt.exists():
        raise ValueError("No receipt: delete only videos uploaded through this tool")
    prior = load_json(receipt)
    vid = str(prior.get("video_id", ""))
    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid) or vid != confirm_id:
        raise ValueError("Confirm ID must equal the receipt video_id exactly; nothing deleted")
    channels = load_json(CHANNELS)
    channel = data.get("channel", "ru")
    token = token_for(channel)
    verify_channel(token, channels[channel])
    r = requests.get(API + "/videos", params={"part": "status,snippet", "id": vid},
                     headers={"Authorization": "Bearer " + token}, timeout=40)
    r.raise_for_status()
    items = r.json().get("items", [])
    if items:
        it = items[0]
        if it["snippet"].get("channelId") != channels[channel]:
            raise ValueError("Video belongs to another channel; nothing deleted")
        if it["status"].get("privacyStatus") != "private":
            raise ValueError("Video is not PRIVATE (%s); public videos are never deleted by tool" % it["status"].get("privacyStatus"))
        d = requests.delete(API + "/videos", params={"id": vid}, headers={"Authorization": "Bearer " + token}, timeout=60)
        if d.status_code != 204:
            raise RuntimeError("YouTube delete failed (HTTP %s)" % d.status_code)
    else:
        # videos.list пуст — перепроверяем по плейлисту загрузок канала (там видны и приватные)
        ch = requests.get(API + "/channels", params={"part": "contentDetails", "mine": "true"},
                          headers={"Authorization": "Bearer " + token}, timeout=40).json()
        uploads = ch["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
        page, seen = "", 0
        for _ in range(10):
            pl = requests.get(API + "/playlistItems", params={"part": "contentDetails", "playlistId": uploads, "maxResults": 50, "pageToken": page},
                              headers={"Authorization": "Bearer " + token}, timeout=40).json()
            ids = [x["contentDetails"]["videoId"] for x in pl.get("items", [])]
            seen += len(ids)
            if vid in ids:
                raise RuntimeError("Video still listed in uploads but videos.list is empty (scope?) — NOT deleted")
            page = pl.get("nextPageToken") or ""
            if not page:
                break
        print("Video not found on YouTube (checked videos.list + %d uploads):" % seen, vid)
    atomic_json(receipt, {**prior, "status": "deleted", "deleted_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                          "deleted_reason": "owner decision"})
    print("YOUTUBE_DELETE_OK", vid)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("operation", choices=["check", "preflight", "reserve", "send", "schedule", "delete"])
    parser.add_argument("--confirm-video-id", default="")
    parser.add_argument("--manifest", required=True)
    parser.add_argument("--video-file", default="")
    parser.add_argument("--expected-publish-at", default="")
    parser.add_argument("--expected-request-id", default="")
    args = parser.parse_args()
    file = manifest_path(args.manifest)
    data = load_json(file)
    if args.operation == "delete":
        return youtube_delete(file, data, args.confirm_video_id)
    if args.operation == "schedule" and args.expected_publish_at:
        if event_time(data.get("publish_at", "")) != event_time(args.expected_publish_at):
            raise ValueError("Stale schedule request: manifest date changed; no YouTube update")
    if args.operation == "schedule" and args.expected_request_id:
        if (data.get("schedule_request") or {}).get("id") != args.expected_request_id:
            raise ValueError("Stale schedule request ID; no YouTube update")
    channels = load_json(CHANNELS)
    if data.get("source", {}).get("type") == "uploaded" and args.operation != "schedule":
        raise ValueError("Existing uploaded video: only schedule is allowed; NEVER re-upload")
    channel, expected_id, publish_at = validate(data, channels)
    validate_queue(file, data, channels)
    receipt = receipt_path(file)
    when_text = publish_at.isoformat() if publish_at else "none (review upload, stays PRIVATE)"
    if args.operation == "schedule":
        if publish_at is None:
            raise ValueError("Add publish_at to the manifest before scheduling")
        if not receipt.exists():
            raise ValueError("No receipt: the video was not uploaded through this tool")
        prior = load_json(receipt)
        vid = str(prior.get("video_id", ""))
        if prior.get("status") not in ("uploaded", "scheduled") or not re.fullmatch(r"[A-Za-z0-9_-]{11}", vid):
            raise ValueError("Receipt has no uploaded video ID: manual intervention required")
        if data.get("source", {}).get("type") == "uploaded":
            source = data["source"]
            # Квитанции one-time заливки (kino_008 и др.) хранят хеш как expected_sha256 и без channel.
            prior_sha = prior.get("source_sha256") or prior.get("sha256") or prior.get("expected_sha256")
            if (vid != source["video_id"] or prior.get("channel", channel) != channel
                    or prior_sha != source["sha256"]):
                raise ValueError("Existing upload receipt/source mismatch; scheduling blocked")
        token = token_for(channel)
        verify_channel(token, expected_id)
        got = youtube_schedule(vid, data, publish_at, token)
        atomic_json(receipt, {**prior, "status": "scheduled", "publish_at_utc": got,
                              "privacy_status": "private", "schedule_confirmed_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                              "schedule_request_id": args.expected_request_id or None})
        print("YOUTUBE_SCHEDULE_OK https://youtu.be/%s publishAt=%s" % (vid, got))
        return
    digest = hashlib.sha256(file.read_bytes()).hexdigest()
    if args.operation == "check":
        if receipt.exists():
            raise ValueError("Previously reserved/uploaded: " + str(receipt.relative_to(ROOT)))
        print("CHECK OK: channel=%s, publish_at=%s, mode=PRIVATE until scheduled release" %
              (channel, when_text))
        print("Metricool appointments are NOT visible here: inspect its existing queue during migration.")
        return
    if args.operation == "preflight":
        if receipt.exists():
            raise ValueError("A previous reservation exists: inspect YouTube Studio")
        video = Path(args.video_file)
        if not args.video_file or not video.is_file() or video.suffix.lower() != ".mp4" or video.stat().st_size < 1000:
            raise ValueError("Reviewed MP4 missing, not an MP4, or empty")
        access = token_for(channel)
        verify_channel(access, expected_id)
        print("PREFLIGHT OK: OAuth matches %s; MP4 exists; upload has NOT started" % expected_id)
        return
    if args.operation == "reserve":
        if receipt.exists():
            raise ValueError("Receipt already exists; manual reconciliation required")
        atomic_json(receipt, {"status": "reserved", "manifest": str(file.relative_to(ROOT)),
                              "manifest_sha256": digest, "channel": channel,
                              "publish_at_utc": publish_at.isoformat() if publish_at else None,
                              "note": "A reserved attempt must NEVER be automatically retried."})
        print("RESERVED " + str(receipt.relative_to(ROOT)))
        return
    if not receipt.exists():
        raise ValueError("No reservation receipt: run reserve and persist it BEFORE uploading")
    prior = load_json(receipt)
    if prior.get("status") != "reserved" or prior.get("manifest_sha256") != digest:
        raise ValueError("Receipt state/hash mismatch: manual intervention required")
    if not args.video_file:
        raise ValueError("--video-file required for send")
    # Upload outcome may remain uncertain after a network error. Do not re-run 'send'.
    # The workflow writes a durable reservation commit before reaching this point.
    token = token_for(channel)
    verify_channel(token, expected_id)
    vid = youtube_upload(args.video_file, data, publish_at, token)
    atomic_json(receipt, {**prior, "status": "uploaded", "video_id": vid,
                          "video_url": "https://youtu.be/" + vid})
    print("YOUTUBE_UPLOAD_OK https://youtu.be/" + vid)


if __name__ == "__main__":
    try:
        main()
    except (ValueError, RuntimeError, KeyError, json.JSONDecodeError) as exc:
        print("ERROR: " + str(exc), file=sys.stderr)
        sys.exit(1)

