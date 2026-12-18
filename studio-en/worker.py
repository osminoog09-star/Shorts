"""Single private EN worker. No public listener and no local PC fallback."""
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import time
from zoneinfo import ZoneInfo
import re

import edit_en
import rewards_en
import youtube_en as yt
from youtube_en import check

ZONE = ZoneInfo("Europe/Tallinn")


def today():
    return datetime.now(ZONE).date().isoformat()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def validate(folder, job):
    yt.metadata(job)
    check(re.fullmatch(rewards_en.KEY,job["campaign"]), "Wrong campaign")
    check(all(job.get(k) is True for k in ("rights","brief_reviewed","quality_checked","release")),
          "Approval incomplete")
    check(time.time() < job["valid_until"] <= time.time()+86400, "Expired or excessive review window")
    check(re.fullmatch(r"[a-f0-9]{64}", job["brief_sha256"]), "Invalid brief")
    check(job["source_url"].startswith("https://") and job["source_url"] in job["description"]
          and job["tag"].startswith("@") and job["tag"] in job["description"], "Attribution missing")
    rules = json.loads(Path(os.environ["EN_RULES"]).read_text(encoding="utf-8-sig"))
    rule = rules.get(job["campaign"])
    check(rule and all(rule[k]==job[k] for k in ("source_url","tag","allow_ai","brief_sha256")),
          "Source or campaign not authorized")
    check(rule["allow_ai"] is True or (job["voice"]=="original" and job["synthetic"] is False),
          "Original episode only")
    check(job["hashes"]==rule["hashes"], "Unapproved media")
    for name in ("source.mp4","logo.png"):
        file = folder/name
        check(not file.is_symlink() and file.is_file() and sha(file)==job["hashes"][name],"Asset mismatch")
    begin, duration = job["start_ms"], job["duration_ms"]
    check(type(begin) is int and type(duration) is int and begin>=0 and 10000<=duration<=60000,"Bad cut")
    return job["hashes"]["source.mp4"], begin, begin+duration


def history(job, exclude=None):
    token, up, update = yt.credentials()
    check(up and update,"Missing permissions")
    result = yt.request(yt.API+"playlistItems?part=snippet,contentDetails&maxResults=50&playlistId=UU"+
                        yt.CHANNEL[2:],bearer=token)
    count = 0
    for row in result["items"]:
        snippet = row["snippet"]
        check(snippet["channelId"]==yt.CHANNEL,"Wrong history")
        if row["contentDetails"]["videoId"]==exclude:
            continue
        check(snippet["title"].strip().casefold()!=job["title"].strip().casefold(),"Duplicate title")
        date = row["contentDetails"].get("videoPublishedAt") or snippet["publishedAt"]
        count += datetime.fromisoformat(date).astimezone(ZONE).date().isoformat()==today()
    check(count<2,"Daily limit")


def ledger(path):
    db = sqlite3.connect(path, isolation_level=None)
    db.execute("""CREATE TABLE IF NOT EXISTS jobs (
        id TEXT PRIMARY KEY, source TEXT, start INTEGER, stop INTEGER, day TEXT,
        stage TEXT, video TEXT, released REAL, receipt TEXT)""")
    return db


def reserve(db, key, cut):
    src, start, stop = cut
    db.execute("BEGIN IMMEDIATE")
    try:
        check(not db.execute("SELECT 1 FROM jobs WHERE stage!='submitted'").fetchone(),"Unresolved item")
        check(not db.execute("SELECT 1 FROM jobs WHERE source=? AND start<? AND stop>?",
                             (src,stop,start)).fetchone(),"Overlapping cut")
        check(db.execute("SELECT count(*) FROM jobs WHERE day=?",(today(),)).fetchone()[0]<2,"Daily limit")
        db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,'uploading',NULL,NULL,NULL)", (key,*cut,today()))
        db.commit()
    except Exception:
        db.rollback()
        raise


def run(folder, db, form):
    manifest = folder/"release.json"
    check(not folder.is_symlink() and not manifest.is_symlink(),"Unsafe directory")
    key = sha(manifest)
    if db.execute("SELECT 1 FROM jobs WHERE id=?", (key,)).fetchone():
        return False
    job = json.loads(manifest.read_text(encoding="utf-8-sig"))
    cut = validate(folder,job)
    history(job)
    form.prepare(job)
    with tempfile.TemporaryDirectory() as tmp:
        movie = edit_en.render(folder,job,Path(tmp))
        check(time.time()<job["valid_until"] and sha(manifest)==key,"Review expired or changed")
        reserve(db,key,cut)
        vid = yt.private_upload(job,movie)
    db.execute("UPDATE jobs SET video=?,stage='private' WHERE id=?",(vid,key))
    token, _, _ = yt.credentials()
    for _ in range(60):
        video = yt.read_video(vid,token)
        status = video["status"]
        check(status["privacyStatus"]=="private" and status["uploadStatus"] in ("uploaded","processed"),
              "Unexpected upload status")
        if status["uploadStatus"]=="processed":
            break
        time.sleep(10)
    else:
        raise TimeoutError("Processing incomplete")
    history(job,vid)
    form.prepare(job)
    check(time.time()<job["valid_until"] and sha(manifest)==key and
          db.execute("SELECT day FROM jobs WHERE id=?",(key,)).fetchone()[0]==today(),"Approval expired")
    released = time.time()
    db.execute("UPDATE jobs SET stage='publishing',released=? WHERE id=?",(released,key))
    url = yt.publish(job,vid)
    db.execute("UPDATE jobs SET stage='awaiting_receipt' WHERE id=?",(key,))
    check(form.submit(url,released)==vid,"Receipt mismatch")
    db.execute("UPDATE jobs SET stage='submitted',receipt=? WHERE id=?",(vid,key))
    return True


def main():
    import fcntl
    os.umask(0o077)
    root = Path(os.environ["EN_STATE"]).resolve(strict=True)
    lock = (root/"worker.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX|fcntl.LOCK_NB)
    if sys.argv[1:]==["login"]:
        with rewards_en.browser(root/"profile",True) as form:
            form.page.goto(rewards_en.BASE+"settings")
            input("Sign in on this host, then press Enter. ")
            form.account()
        return
    if len(sys.argv)==3 and sys.argv[1]=="inspect":
        with rewards_en.browser(root/"profile") as form:
            form.account()
            card = rewards_en.live_card(sys.argv[2])
            print(json.dumps(dict(campaign=card["key"], campaign_title=card["title"],
                                  terms=card["youtube"], brief_sha256=form.brief(card["key"]))))
        return
    check(sys.argv[1:]==["serve"] and os.environ.get("EN_EXCLUSIVE_PUBLISHER")==yt.CHANNEL,
          "Single-publisher handover required")
    db = ledger(root/"ledger.db")
    while True:
        try:
            if db.execute("SELECT 1 FROM jobs WHERE stage!='submitted'").fetchone():
                raise RuntimeError("Reconcile pending external action")
            for path in sorted(Path(os.environ["EN_QUEUE"]).resolve(strict=True).glob("*/release.json")):
                if db.execute("SELECT 1 FROM jobs WHERE id=?",(sha(path),)).fetchone():
                    continue
                with rewards_en.browser(root/"profile") as form:
                    run(path.parent,db,form)
                break
            print("Queue checked",flush=True)
        except Exception as exc:
            print("Paused:", type(exc).__name__,flush=True)
        time.sleep(600)


if __name__=="__main__":
    main()
