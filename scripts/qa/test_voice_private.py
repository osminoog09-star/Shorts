#!/usr/bin/env python3
"""Offline fail-closed regression tests. No real Google OAuth or voice bytes."""
from io import BytesIO
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from denis_voice_tts import VoiceError, job_config, asr_match, pick_take
from voice_private_io import VoicePrivateError, fetch_refs, approved, verify_refs, upload_result, fetch_result


class FakeGoogle:
    def __init__(self, files, corrupt=""):
        self.files = files
        self.corrupt = corrupt
        self.urls = []

    def __call__(self, request, timeout=None):
        self.urls.append(request.full_url)
        if "oauth2.googleapis.com" in request.full_url:
            return BytesIO(b'{"access_token":"fake-token"}')
        if "/drive/v3/files/" in request.full_url:
            file_id = request.full_url.split("/drive/v3/files/")[-1].split("?")[0]
            data = self.files[file_id]
            return BytesIO(b"CORRUPT" if self.corrupt == file_id else data)
        if "uploadType=multipart" in request.full_url:
            # Fake a server-verified result from the multipart request body.
            raw = request.data
            import re
            name = re.search(rb'"name":\s*"([^"]+)"', raw).group(1).decode()
            return BytesIO(json.dumps({"id":"uploaded12345", "name":name}).encode())
        if request.full_url.startswith("https://www.googleapis.com/drive/v3/files?"):
            return BytesIO(b'{"id":"foldernew123456","name":"test_claude"}')
        raise AssertionError(request.full_url)


class VoiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.file_ids = {
            "reference_wav":"voicewav123456",
            "reference_text":"voicetext123456",
            "params":"voiceparams123456",
        }
        self.files = {
            "voicewav123456": b"\x01\x02" * 160000,
            "voicetext123456": b"Denis reference text sample longer than 20 bytes",
            "voiceparams123456": b'{"voice_id":"denis-qwen3tts-reference-v1","no_fallback":true,"model_id":"Qwen/Qwen3-TTS-12Hz-1.7B-Base"}'
        }
        a = {
            "reference_wav":("reference_clean.wav","voicewav123456"),
            "reference_text":("ref_text.txt","voicetext123456"),
            "params":("params.json","voiceparams123456"),
        }
        self.data = {
            "version":"denis-qwen3tts-reference-v1",
            "speaker":"denis","voice_id":"denis-qwen3tts-reference-v1",
            "engine":"qwen3-tts-local","no_fallback":True,
            "voice_folder_id":"voicefolder123456",
            "voice_out_folder_id":"voiceout123456",
            "assets":{k:{"name":name, "drive_file_id":id_,
                         "sha256":hashlib.sha256(self.files[id_]).hexdigest()}
                      for k,(name,id_) in a.items()}
        }
        self.manifest = self.root/"approved.json"
        self.manifest.write_text(json.dumps(self.data))
        self.env = {"GDRIVE_REFRESH_TOKEN":"private-refresh",
                    "YOUTUBE_OAUTH_CLIENT_ID":"client","YOUTUBE_OAUTH_CLIENT_SECRET":"secret"}

    def test_fetch_result_checks_sha(self):
        wav=b"RIFF"+b"\x01"*500
        man={"job_id":"demo_job","voice_id":"denis-qwen3tts-reference-v1",
             "utterances":[{"id":"m1","source_file":"audio/m1.wav","sha256":hashlib.sha256(wav).hexdigest()}]}
        def opener(request,timeout=None,bad=False):
            u=request.full_url
            if "oauth2" in u: return BytesIO(b'{"access_token":"fake-token"}')
            if "demo_job" in u: return BytesIO(b'{"files":[{"id":"folder1234567","name":"demo_job"}]}')
            if "folder1234567" in u: return BytesIO(b'{"files":[{"id":"man","name":"manifest.json"},{"id":"wav","name":"m1.wav"}]}')
            return BytesIO(json.dumps(man).encode() if "/man?" in u else (b"X" if bad else wav))
        fetch_result(self.manifest,self.root/"res","demo_job",self.env,opener=opener)
        self.assertEqual((self.root/"res/audio/m1.wav").read_bytes(),wav)
        with self.assertRaises(VoicePrivateError):
            fetch_result(self.manifest,self.root/"bad","demo_job",self.env,opener=lambda r,timeout=None:opener(r,timeout,True))

    def test_pick_take_prefers_live_among_accurate(self):
        rows=[{"asr":.99,"cps":14,"f0_std":1.8},{"asr":.95,"cps":15,"f0_std":3.4},
              {"asr":.70,"cps":14,"f0_std":4.5},{"asr":.99,"cps":14,"f0_std":9.0}]
        self.assertIs(pick_take(rows),rows[1])
        self.assertIs(pick_take([rows[2],{"asr":.85,"cps":30,"f0_std":2}])["asr"]==.85,True)

    def test_fetch_all_three_private_assets_and_verify_hash(self):
        opener=FakeGoogle(self.files)
        dest=self.root/"private"
        fetch_refs(self.manifest,dest,self.env,opener=opener)
        verify_refs(self.manifest,dest)
        self.assertEqual((dest/"reference_clean.wav").read_bytes(),self.files["voicewav123456"])
        self.assertEqual(len(opener.urls),4)
        self.assertNotIn("private-refresh",str(opener.urls))

    def test_tampered_reference_stops_all(self):
        dest=self.root/"private"
        with self.assertRaisesRegex(VoicePrivateError,"SHA256 mismatch"):
            fetch_refs(self.manifest,dest,self.env,opener=FakeGoogle(self.files,corrupt="voicetext123456"))
        self.assertFalse((dest/"reference_clean.wav").exists())

    def test_no_secret_fails_before_downloading_voice(self):
        with self.assertRaisesRegex(Exception,"GDRIVE_REFRESH_TOKEN"):
            fetch_refs(self.manifest,self.root/"private",{},opener=FakeGoogle(self.files))

    def test_approved_wrong_voice_is_rejected(self):
        self.data["voice_id"]="other-male"
        self.manifest.write_text(json.dumps(self.data))
        with self.assertRaisesRegex(VoicePrivateError,"чужой голос"):
            approved(self.manifest)

    def test_job_schema_rate_and_duplicate(self):
        path=self.root/"job.json"
        obj={"job_id":"test_claude","speaker":"denis","voice_id":"denis-qwen3tts-reference-v1",
             "utterances":[{"id":"intro","text":"Это проверка моего голоса","rate":1.0}]}
        path.write_text(json.dumps(obj))
        self.assertEqual(job_config(path)[0],"test_claude")
        obj["utterances"][0]["rate"]=2.0
        path.write_text(json.dumps(obj))
        with self.assertRaisesRegex(VoiceError,"rate"):
            job_config(path)

    def test_explicit_asr_spelling_keeps_original_voice_text(self):
        text = "Это был фильм «Апгрейд»."
        heard = "Это был фильм Upgrade."
        self.assertLess(asr_match(text, heard)[0], 0.8)
        score, spelling = asr_match(text, heard, [heard])
        self.assertEqual(score, 1.0)
        self.assertEqual(spelling, heard)
        self.assertLess(asr_match(text, "Совсем другая реплика", [heard])[0], 0.8)
        self.assertEqual(asr_match(text, "", [heard])[0], 0.0)

    def test_long_russian_transcript_survives_initial_spelling_difference(self):
        expected = ("Заказчик из оранжереи соглашается перенести столы под стеклянную крышу. "
                    "Управляющий ещё спорит про пригласительные, но дочь заказчика уже таскает стулья сама. "
                    "Ей нравится, как дождь будет стучать над гостями.")
        heard = ("Заказчика за ранджерей соглашаются перенести столы под стеклянную крышу. "
                 "Управляющие еще спорят про пригласительные, но дочь заказчика уже таскает столь я сама. "
                 "Ей нравится, как дождь будет стучать над гостями.")
        self.assertGreater(asr_match(expected, heard)[0], 0.95)
        self.assertLess(asr_match(expected, "Гости отменили праздник и уехали домой.")[0], 0.80)

    def test_long_different_russian_content_is_still_rejected(self):
        expected = "Нора проверяет давление в трубе и записывает фактические показания. " * 5
        wrong = "Покупатель уехал на вокзал и приобрёл билеты на последний поезд. " * 5
        self.assertLess(asr_match(expected, wrong)[0], 0.80)

    def test_job_rejects_invalid_asr_spelling_aliases(self):
        path = self.root / "job.json"
        obj = {"job_id":"test_claude", "speaker":"denis", "voice_id":"denis-qwen3tts-reference-v1",
               "utterances":[{"id":"title", "text":"Это был фильм Апгрейд", "rate":1.0,
                              "asr_text_aliases":"arbitrary string"}]}
        path.write_text(json.dumps(obj))
        with self.assertRaisesRegex(VoiceError, "asr_text_aliases"):
            job_config(path)

    def test_private_drive_upload_never_uploads_reference(self):
        out=self.root/"result";(out/"audio").mkdir(parents=True)
        wav=out/"audio/intro.wav";wav.write_bytes(b"FAKE_LOCAL_TTS_WAVE"*100)
        obj={"job_id":"test_claude","voice_id":"denis-qwen3tts-reference-v1",
             "utterances":[{"id":"intro","source_file":"audio/intro.wav",
                            "sha256":hashlib.sha256(wav.read_bytes()).hexdigest()}]}
        (out/"manifest.json").write_text(json.dumps(obj))
        opener=FakeGoogle(self.files)
        receipt=upload_result(self.manifest,out,"test_claude",self.env,opener=opener)
        self.assertEqual(len(receipt["files"]),2)
        self.assertTrue(receipt["folder_url"].endswith("foldernew123456"))
        self.assertTrue(all("reference" not in a["name"] for a in receipt["files"]))


if __name__ == "__main__":
    unittest.main()
