"""Participant-facing Content Rewards UI, only for a dedicated EN browser."""
from contextlib import contextmanager
import hashlib
import os
import re
import time

import requests
import youtube_en as yt
from playwright.sync_api import sync_playwright
from public_feed import KEY, SITE, detail, fetch
from youtube_en import check

BASE = SITE+"/c/"
ACK = "I've read the requirements and accept that non-compliant clips may be auto-rejected."


def live_card(key):
    check(re.fullmatch(KEY,key), "Invalid campaign ID")
    with requests.Session() as session:
        card = detail(key, fetch(session, BASE+"campaigns/"+key))
    check(card["status"]=="Accepting clips" and "YouTube" in card["platforms"] and
          card["youtube"] and re.search(r"\$[1-9][0-9,.]* of .*budget left",card["summary"]),
          "Inactive, unsupported or unknown budget")
    return card


def digest(text):
    return hashlib.sha256(" ".join(text.split()).encode()).hexdigest()


def linked_handle():
    token, _, _ = yt.credentials()
    channel, = yt.request(yt.API+"channels?part=snippet&mine=true", bearer=token)["items"]
    check(channel["id"]==yt.CHANNEL and channel["snippet"]["customUrl"].startswith("@"),"Unexpected account")
    return channel["snippet"]["customUrl"]


class Form:
    def __init__(self, page):
        self.page = page
        self.ready = False

    def visit(self, path):
        url = BASE+path
        self.page.goto(url, wait_until="domcontentloaded")
        check(self.page.url.rstrip("/")==url,"Session required")

    def account(self):
        self.visit("settings")
        p = self.page
        p.get_by_role("tab",name="Accounts",exact=True).click()
        row = p.get_by_role("row").filter(has=p.get_by_text(re.compile("^"+re.escape(linked_handle())+"$",re.I)))
        row.get_by_text("YouTube",exact=True).wait_for()
        row.get_by_text("Connected",exact=True).wait_for()

    def brief(self, key):
        check(re.fullmatch(KEY,key),"Bad key")
        self.visit("campaigns/"+key)
        p = self.page
        p.get_by_text("Joined",exact=True).first.wait_for()
        p.get_by_role("button", name="Submit clip",exact=True).wait_for()
        p.get_by_text("Brief",exact=True).first.wait_for()
        text = p.locator("body").inner_text()
        match = re.search(r"(?:^|\n)Brief\s*\n(.+?)\nTop clippers(?:\n|$)", text, re.S)
        check(match and len(match[1])>60 and "Show more" not in match[1], "Incomplete brief")
        return digest(match[1])

    def prepare(self, job):
        self.ready = False
        key = job["campaign"]
        card = live_card(key)
        check(card["youtube"]==job["terms"] and card["title"]==job["campaign_title"],"Terms changed")
        self.account()
        check(self.brief(key)==job["brief_sha256"],"Brief changed")
        self.url = BASE+"campaigns/"+key
        self.page.get_by_role("button", name="Submit clip",exact=True).click()
        d = self.page.get_by_role("dialog",name="Submit clip",exact=True)
        self.field = d.get_by_role("textbox",name="Clip link",exact=True)
        self.field.wait_for()
        self.ack = d.get_by_role("checkbox",name=ACK,exact=True)
        self.button = d.get_by_role("button",name="Submit clip",exact=True)
        check("30 minutes" in " ".join(d.inner_text().split()) and self.ack.is_enabled() and
              self.button.is_visible() and self.field.is_editable() and not self.field.input_value(),
              "Unexpected submission form")
        self.ready = True

    def submit(self, url, released):
        check(self.ready and self.page.url.rstrip("/")==self.url and
              re.fullmatch(r"https://www\.youtube\.com/shorts/[A-Za-z0-9_-]{11}",url), "Wrong destination")
        self.ready = False
        self.field.fill(url)
        self.ack.check()
        check(self.field.input_value()==url and self.page.url.rstrip("/")==self.url and
              0 <= time.time()-released < 27*60,"Expired or changed")
        self.button.click(timeout=45000)
        self.page.get_by_text(re.compile(r"^Clip submitted[.!]?$",re.I)).first.wait_for(timeout=20000)
        self.visit("submissions")
        video = url.rsplit("/",1)[1]
        links = self.page.locator(f'a[href*="/shorts/{video}"],a[href*="watch?v={video}"]')
        links.first.wait_for(timeout=20000)
        href = links.first.get_attribute("href")
        check(re.fullmatch(r"https://(?:www\.)?youtube\.com/(?:watch\?v=|shorts/)"+re.escape(video)+r"(?:[?&].*)?",href),
              "Receipt not confirmed")
        return video


@contextmanager
def browser(folder, interactive=False):
    with sync_playwright() as pw:
        ctx = pw.chromium.launch_persistent_context(str(folder), headless=not interactive,
                                                    accept_downloads=False, chromium_sandbox=True,
                                                    env={k:v for k,v in os.environ.items() if
                                                         not k.startswith(("YOUTUBE_","EN_"))})
        try:
            page = ctx.pages[0] if ctx.pages else ctx.new_page()
            page.set_default_timeout(12000)
            yield Form(page)
        finally:
            ctx.close()
