"""Create a private draft from the EN feed. Never submit or enable release."""
import argparse
import json
from pathlib import Path
import re
import hashlib

from youtube_en import CHANNEL, check

KEY = r"[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}"


def draft(root, key, tag, output):
    check(re.fullmatch(KEY,key) and re.fullmatch(r"@[A-Za-z0-9_.-]+",tag),"Bad campaign or tag")
    feed = root.resolve(strict=True)
    check(feed.parts[-3:]==("en","whop","feed"), "Expected the EN feed")
    folder = (feed/key).resolve(strict=True)
    check(folder.parent==feed, "Unexpected campaign directory")
    def data(name):
        p = (folder/name).resolve(strict=True)
        check(p.parent==folder, "File outside campaign")
        return json.loads(p.read_text(encoding="utf-8-sig"))
    card, member = data("public.json"), data("member.json")
    check(card["key"]==key and card["status"]=="Accepting clips" and card["youtube"]
          and member.get("joined") is True,"No active EN membership recorded")
    urls = [s for s in member["links"] if re.fullmatch(r"https://www\.youtube\.com/watch\?v=[\w-]{11}",s)]
    check(len(urls)==1,"Review the authorized source list")
    job = dict(channel=CHANNEL,language="en",campaign=key,campaign_title=card["title"],terms=card["youtube"],
               tag=tag,source_url=urls[0],title="",description=f"#ad {tag}\n{urls[0]}",voice="original",
               allow_ai=False,synthetic=False,made_for_kids=None,captions=[],start_ms=None,duration_ms=None,
               focus=0.5,brief_sha256="",hashes={},rights=False,brief_reviewed=False,quality_checked=False,
               release=False,valid_until=0)
    output.mkdir(mode=0o700,parents=True,exist_ok=False)
    (output/"draft.json").write_text(json.dumps(job,indent=2),encoding="utf8")


def seal_assets(folder):
    src = folder/"draft.json"
    job = json.loads(src.read_text(encoding="utf8"))
    check(job["channel"]==CHANNEL and job["language"]=="en" and job["release"] is False,
          "Only an inactive EN draft may be prepared")
    hashes = {}
    for name in ("source.mp4","logo.png"):
        path = folder/name
        check(not path.is_symlink() and path.is_file() and path.stat().st_size>0, "Missing asset")
        with path.open("rb") as f:
            hashes[name] = hashlib.file_digest(f,"sha256").hexdigest()
    job["hashes"] = hashes
    rule = {k:job[k] for k in ("source_url","tag","allow_ai","brief_sha256","hashes")}
    with (folder/"rules.proposed.json").open("x",encoding="utf8") as out:
        json.dump({job["campaign"]:rule},out,indent=2)
    with (folder/"review.json").open("x",encoding="utf8") as out:
        json.dump(job,out,indent=2)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder",type=Path)
    cli.add_argument("--feed",type=Path)
    cli.add_argument("--campaign")
    cli.add_argument("--tag")
    args = cli.parse_args()
    if args.feed:
        draft(args.feed,args.campaign,args.tag,args.folder)
    else:
        seal_assets(args.folder)
