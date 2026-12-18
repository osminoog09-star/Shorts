import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch, Mock
import subprocess

from playwright.sync_api import sync_playwright
import stage_en
import worker as w
import rewards_en as r
import youtube_en as yt
import edit_en as edit

VID = "AabbCCddee1"
URL = "https://www.youtube.com/shorts/"+VID
KEY = "00000000-0000-0000-0000-000000000001"
BRIEF = "Include the full source and tag the creator. Add a logo in every frame of this test clip."


def fixture():
    return dict(channel=yt.CHANNEL,language="en",title="Test title",
                description="#ad @test https://example.org/episode",tag="@test",
                source_url="https://example.org/episode",campaign=KEY, campaign_title="Demo",
                terms="YouTube Per 1K views", brief_sha256=r.digest(BRIEF),
                voice="original", allow_ai=False, made_for_kids=False,synthetic=False,
                start_ms=500,duration_ms=10000, rights=True,brief_reviewed=True,
                quality_checked=True,release=True,valid_until=time.time()+1800,
                captions=[[0,3000,"One short line."],[3000,6500,"The next line."],[6500,10000,"The last line."]])


class Guards(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = w.ledger(self.root/"state.db")
        self.addCleanup(self.db.close)
        self.job = fixture()
        for name in ("source.mp4","logo.png"):
            (self.root/name).write_bytes(b"fixture")
        self.job["hashes"] = {name:w.sha(self.root/name) for name in ("source.mp4","logo.png")}
        (self.root/"release.json").write_text(json.dumps(self.job))
        rule = self.root/"rules.json"
        rule.write_text(json.dumps({KEY:self.job}))
        env = patch.dict(w.os.environ,{"EN_RULES":str(rule)})
        env.start()
        self.addCleanup(env.stop)

    def test_draft(self):
        feed = self.root/"en"/"whop"/"feed"
        campaign = feed/KEY
        campaign.mkdir(parents=True)
        (campaign/"member.json").write_text(json.dumps(dict(joined=True,links=[
            "https://www.youtube.com/watch?v="+VID])))
        (campaign/"public.json").write_text(json.dumps(dict(key=KEY,status="Accepting clips",
            youtube="YouTube Per 1K views",title="Fixture")))
        dest = self.root/"draft"
        stage_en.draft(feed,KEY,"@example",dest)
        self.assertRaises(ValueError,stage_en.draft,self.root,KEY,"@example",dest)
        for name in ("source.mp4","logo.png"):
            (dest/name).write_bytes(b"fixture")
        stage_en.seal_assets(dest)
        job = json.loads((dest/"review.json").read_text())
        self.assertFalse(job["release"])
        self.assertEqual(job["channel"],yt.CHANNEL)
        self.assertFalse((dest/"release.json").exists())
        self.assertRaises(ValueError,w.validate,dest,job)

    def test_denials(self):
        for bad in (dict(channel="other"),dict(rights=False),dict(voice="fn"),dict(allow_ai=True),dict(valid_until=0),
                    dict(hashes={"source.mp4":"other"}),dict(brief_reviewed=False),
                    dict(description="missing ad"),dict(language="ru"),dict(release=False)):
            with self.assertRaises(ValueError):
                w.validate(self.root,self.job|bad)
        with self.assertRaises(ValueError):
            edit.subtitles([[0,5000,"test"],[4000,10000,"overlap"]],10000)
        with patch.object(yt,"request",side_effect=[{"access_token":"fake","scope":yt.SCOPE},
                                                    {"items":[{"id":"other"}]}]), \
                patch.dict(w.os.environ,{k:"fake" for k in ("YOUTUBE_OAUTH_PC_CLIENT_ID",
                        "YOUTUBE_OAUTH_PC_CLIENT_SECRET","YOUTUBE_REFRESH_TOKEN_EN")}):
            self.assertRaises(ValueError,yt.credentials)

    def test_no_duplicates(self):
        w.reserve(self.db,"1",("foo",0,10))
        self.assertRaises(ValueError,w.reserve,self.db,"2",("foo",10,20))
        self.db.execute("UPDATE jobs SET stage='submitted'")
        self.assertRaises(ValueError,w.reserve,self.db,"2",("foo",9,20))
        w.reserve(self.db,"2",("foo",10,20))
        self.db.execute("UPDATE jobs SET stage='submitted'")
        self.assertRaises(ValueError,w.reserve,self.db,"3",("bar",0,10))

    def test_publisher(self):
        private = yt.metadata(self.job)
        private["snippet"]["channelId"] = yt.CHANNEL
        private["status"]["uploadStatus"] = "processed"
        public = private | {"status":{"privacyStatus":"public"}}
        with patch.object(yt,"credentials",return_value=("fake",True,True)), \
             patch.object(yt,"read_video",side_effect=[private,public]),patch.object(yt,"request") as req:
            self.assertEqual(yt.publish(self.job,VID),URL)
            self.assertEqual(req.call_args.kwargs["method"],"PUT")
        private["paidProductPlacementDetails"]["hasPaidProductPlacement"] = False
        with patch.object(yt,"credentials",return_value=("fake",True,True)), \
             patch.object(yt,"read_video",return_value=private),patch.object(yt,"request") as req:
            self.assertRaises(ValueError,yt.publish,self.job,VID)
            req.assert_not_called()

    def test_chain(self):
        for problem in ("session","receipt","ok"):
            with self.subTest(problem=problem),patch.object(w,"history"),patch.object(edit,"render"), \
                    patch.object(yt,"private_upload",return_value=VID) as upload, \
                    patch.object(yt,"credentials",return_value=("fake",True,True)), \
                    patch.object(yt,"read_video",return_value={"status":{"privacyStatus":"private",
                                                                         "uploadStatus":"processed"}}), \
                    patch.object(yt,"publish",return_value=URL) as publish:
                db = w.ledger(":memory:")
                form = Mock()
                form.submit.return_value=VID
                if problem=="session":
                    form.prepare.side_effect=[None,ValueError()]
                if problem=="receipt":
                    form.submit.side_effect=ValueError()
                if problem=="ok":
                    self.assertTrue(w.run(self.root,db,form))
                else:
                    self.assertRaises(ValueError,w.run,self.root,db,form)
                self.assertFalse(w.run(self.root,db,form))
                self.assertEqual(upload.call_count,1)
                self.assertEqual(publish.call_count,int(problem!="session"))
                stage = db.execute("SELECT stage FROM jobs").fetchone()[0]
                self.assertEqual(stage,dict(session="private",receipt="awaiting_receipt",ok="submitted")[problem])
                db.close()

    def test_media(self):
        def generate(args):
            subprocess.run(["ffmpeg","-v","error","-y",*args],cwd=self.root,check=True)
        generate(["-f","lavfi","-i","testsrc2=s=640x360:r=30","-f","lavfi","-i","sine=frequency=450",
                  "-t","11","-c:v","libx264","-preset","ultrafast","-c:a","aac","source.mp4"])
        generate(["-f","lavfi","-i","color=c=red:s=240x120","-frames:v","1","-threads","1","logo.png"])
        movie = edit.render(self.root,self.job,self.root)
        self.assertGreater(movie.stat().st_size,50000)
        for t in (0.2,9.7):
            rgb = subprocess.check_output(["ffmpeg","-v","error","-ss",str(t),"-i",str(movie),"-vf",
                        "crop=20:20:80:125,scale=1:1","-frames:v","1","-pix_fmt","rgb24","-f","rawvideo","-"])
            self.assertTrue(rgb[0]>210 and rgb[1]<40 and rgb[2]<40)

    @patch.object(r,"linked_handle",lambda:"@english-test")
    def test_ui_offline(self):
        # Entirely synthetic pages. Never touch the live website during CI.
        pages = {"settings":"""<button role="tab">Accounts</button><table><tr>
                 <td>@english-test</td><td>YouTube</td><td>Connected</td></tr></table>""",
                 "campaigns/"+KEY:f"""<div>Joined</div><div>Brief</div><div>{BRIEF}</div>
                 <div>Top clippers</div><button onclick="document.querySelector('dialog').showModal()">Submit clip</button>
                 <dialog aria-label="Submit clip">30 minutes<input aria-label="Clip link">
                 <label><input type="checkbox">{r.ACK}</label>
                 <button onclick="this.textContent='Clip submitted'">Submit clip</button></dialog>""",
                 "submissions":f'<a href="https://www.youtube.com/watch?v={VID}">pending</a>'}
        with sync_playwright() as pw, patch.object(r,"live_card",return_value={"title":"Demo","youtube":self.job["terms"]}):
            browser = pw.chromium.launch()
            p = browser.new_page()
            p.set_default_timeout(2500)
            p.route("**/*",lambda route:route.fulfill(content_type="text/html",
                    body=pages.get(route.request.url.removeprefix(r.BASE),"")))
            form = r.Form(p)
            form.prepare(self.job)
            self.assertRaises(ValueError,form.submit,URL,time.time()-1800)
            form.prepare(self.job)
            self.assertEqual(form.submit(URL,time.time()),VID)
            self.assertRaises(ValueError,form.submit,URL,time.time())
            browser.close()


if __name__=="__main__":
    unittest.main()
