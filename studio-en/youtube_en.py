"""EN-only API client. The probe never uploads or updates a video."""
import json
import os
import re
import sys
import urllib.parse
import urllib.request

CHANNEL = "UC-ttUN3PMW5tM4xtpRTCFyw"
API = "https://www.googleapis.com/youtube/v3/"
SCOPE = "https://www.googleapis.com/auth/youtube"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(url, *, bearer=None, data=None, method=None, mime="application/json"):
    headers = {"Accept": "application/json", "Content-Type": mime}
    if bearer:
        headers["Authorization"] = "Bearer " + bearer
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.build_opener(NoRedirect).open(req, timeout=100) as response:
        return json.load(response)


def credentials():
    params = {
        "client_id": os.environ["YOUTUBE_OAUTH_PC_CLIENT_ID"],
        "client_secret": os.environ["YOUTUBE_OAUTH_PC_CLIENT_SECRET"],
        "refresh_token": os.environ["YOUTUBE_REFRESH_TOKEN_EN"],
        "grant_type": "refresh_token",
    }
    check(all(params.values()), "Missing EN credentials")
    info = request("https://oauth2.googleapis.com/token", data=urllib.parse.urlencode(params).encode(),
                   mime="application/x-www-form-urlencoded")
    bearer = info["access_token"]
    scopes = set(info.get("scope", "").split())
    channels = request(API + "channels?part=id&mine=true&maxResults=50", bearer=bearer)
    check([x["id"] for x in channels["items"]] == [CHANNEL] and not channels.get("nextPageToken"),
          "Expected exactly one EN channel")
    can_upload = bool({SCOPE, SCOPE+".upload", SCOPE+".force-ssl"} & scopes)
    can_update = bool({SCOPE, SCOPE+".force-ssl"} & scopes)
    return bearer, can_upload, can_update


def metadata(job):
    check(job.get("channel") == CHANNEL and job.get("language") == "en", "EN only")
    title, description = job["title"], job["description"]
    check(isinstance(title, str) and 1 <= len(title.strip()) <= 100, "Invalid title")
    check(isinstance(description, str) and len(description.encode()) <= 5000 and
          re.search(r"(?i)(?:^|\s)#ad\b", description), "Missing ad disclosure")
    check(not re.search(r"[<>]", title+description), "Invalid metadata")
    check(type(job["made_for_kids"]) is bool and type(job["synthetic"]) is bool, "Missing disclosures")
    return {"snippet":{"title":title, "description":description, "defaultLanguage":"en",
                       "defaultAudioLanguage":"en", "categoryId":"22"},
            "status":{"privacyStatus":"private", "selfDeclaredMadeForKids":job["made_for_kids"],
                      "containsSyntheticMedia":job["synthetic"]},
            "paidProductPlacementDetails":{"hasPaidProductPlacement":True}}


def private_upload(job, file):
    import secrets
    meta = metadata(job)
    token, upload, update = credentials()
    check(upload and update, "Insufficient scopes")
    check(0 < file.stat().st_size <= 100_000_000, "Video exceeds worker limit")
    boundary = secrets.token_hex(18)
    prefix = ("--" + boundary + "\r\nContent-Type: application/json; charset=UTF-8\r\n\r\n" +
              json.dumps(meta) + "\r\n--" + boundary + "\r\nContent-Type: video/mp4\r\n\r\n")
    payload = prefix.encode() + file.read_bytes() + ("\r\n--"+boundary+"--\r\n").encode()
    url = ("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=multipart"
           "&part=snippet,status,paidProductPlacementDetails&notifySubscribers=false")
    item = request(url, bearer=token, data=payload, mime="multipart/related; boundary="+boundary)
    check(item["snippet"]["channelId"] == CHANNEL and item["status"]["privacyStatus"] == "private",
          "Unexpected upload destination")
    check(re.fullmatch(r"[\w-]{11}", item["id"]), "Invalid video identifier")
    return item["id"]


def read_video(video_id, token):
    check(re.fullmatch(r"[\w-]{11}", video_id), "Invalid video identifier")
    result = request(API+"videos?part=snippet,status,paidProductPlacementDetails&id="+video_id, bearer=token)
    video, = result["items"]
    check(video["snippet"]["channelId"] == CHANNEL, "Wrong channel")
    return video


def publish(job, video_id):
    meta = metadata(job)
    token, _, update = credentials()
    check(update, "Missing video update permission")
    video = read_video(video_id, token)
    check(video["status"]["privacyStatus"] == "private" and video["status"]["uploadStatus"] == "processed",
          "Video not ready")
    check(video["paidProductPlacementDetails"]["hasPaidProductPlacement"] is True, "Missing paid promotion label")
    check(all(video["snippet"].get(k)==meta["snippet"][k] for k in ("title","description")), "Metadata changed")
    payload = {"id":video_id, "status":dict(meta["status"],privacyStatus="public")}
    request(API+"videos?part=status", bearer=token, method="PUT", data=json.dumps(payload).encode())
    check(read_video(video_id,token)["status"]["privacyStatus"]=="public","Public status not confirmed")
    return "https://www.youtube.com/shorts/"+video_id


if __name__ == "__main__":
    if sys.argv[1:] != ["probe"]:
        raise SystemExit("Read-only probe expected")
    try:
        _, upload, update = credentials()
    except Exception as exc:
        raise SystemExit("EN probe failed: "+type(exc).__name__) from None
    print("Exact EN channel verified. Upload scope: %s. Update scope: %s." % (upload,update))
    if not (upload and update):
        raise SystemExit("The existing EN grant is insufficient or scopes are not advertised")
