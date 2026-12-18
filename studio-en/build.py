"""Build the English VideoSpawner catalogue. Only open, unauthenticated pages."""
import datetime as dt
import json
import math
import os
import re
import time
from pathlib import Path
import requests
from public_feed import SITE, INDEX, Blocked, detail, discover, fetch, stamp

def evaluate(record):
    text = record["title"] + " " + record["rules"][:700]
    pricing = record["youtube"]
    rate = re.search(r"Per 1K views\s+(?:Up to\s+)?\$([\d,.]+)\s+Min payout\s+\$([\d,.]+)", pricing, re.I)
    threshold = None
    if rate:
        cpm, minimum = (float(n.replace(",", "")) for n in rate.groups())
        if cpm > 0:
            threshold = math.ceil(minimum * 1000 / cpm - 1e-8)
    flags = []
    if re.search(r"casino|gambling|betting|poker|forex|prop firm|crypto|fundingpips|trading|investment|weight loss|glp-1|mad honey|guaranteed profit|TJR \$", text, re.I):
        flags.append("excluded")
    if re.search(r"tier\s*1|\d+\s*%|US.only|US\+UK|US audience|by audience country|country data|only.*(?:UK|USA)|dedicated account|followers required", text, re.I):
        flags.append("audience")
    if re.search(r"france|french only|^FR |Gagne |Spanish only|hablando|german.only|UK clipping|SEA \(|klage|korea|français|brazil only", text, re.I):
        flags.append("locale")
    if re.search(r"mandatory discord|must join.*discord|no automated|manual only", text, re.I):
        flags.append("manual")
    active = "youtube" in record["platforms"].lower() and record["status"].lower()=="accepting clips"
    return {"youtubeOpen":active,"minViews":threshold,"flags":flags,
            "review":bool(active and not flags and threshold and threshold<=2000)}

def build():
    started = stamp()
    session = requests.Session()
    session.headers["User-Agent"] = "StudioCatalog/1.0 (public index build)"
    cards = discover(fetch(session, INDEX))[:120]
    if not cards:
        raise ValueError("No index available")
    print("Index entries:", len(cards), flush=True)
    records = []
    errors = 0
    consecutive = 0
    for card in cards:
        time.sleep(1.5)
        key = card["key"]
        try:
            page = fetch(session, SITE+"/c/campaigns/"+key)
            record = detail(key, page)
            record["screen"] = evaluate(record)
            records.append(record)
            consecutive = 0
        except Blocked:
            raise RuntimeError("Access restricted. No retries.") from None
        except (ValueError, requests.RequestException):
            errors += 1
            consecutive += 1
            if consecutive >= 5:
                raise RuntimeError("Catalogue source unavailable") from None
    if len(records) < max(1,len(cards)*0.6):
        raise ValueError("Partial data, preserve previous catalogue")
    report = {"version":1,"scope":"en","started":started,"at":stamp(),
              "run":os.environ.get("GITHUB_RUN_ID","test"),"cards":cards,
              "records":records,"errors":errors}
    print("Validated:",len(records),"YouTube:",sum(x["screen"]["youtubeOpen"] for x in records),
          "shortlist:",sum(x["screen"]["review"] for x in records),"unavailable:",errors)
    return report

if __name__=="__main__":
    Path("catalogue.json").write_text(json.dumps(build(),ensure_ascii=False),encoding="utf-8")
