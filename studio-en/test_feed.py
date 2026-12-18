import unittest
from public_feed import parse, discover, detail, campaign_id
from build import evaluate

class Tests(unittest.TestCase):
    def test_links(self):
        uid = "12345678-4321-4321-abcd-000000000000"
        addr = "/c/campaigns/"+uid
        a = '<a aria-label="Preview Demo" href="'+addr+'">demo</a>'
        self.assertEqual(len(discover(parse(a+a))),1)
        self.assertIsNone(campaign_id("https://example.net"+addr))
        self.assertIsNone(campaign_id(addr+"/private"))
        html = ("<p>Demo. Platforms: YouTube. Status: Accepting clips.</p>"
                "<h1>Test</h1><p>Brief</p><p>YouTube</p><p>Per 1K views</p>"
                "<p>$1.50</p><p>Min payout</p><p>$2.00</p><script>hidden</script>")
        entry=detail(uid,parse(html))
        self.assertNotIn("hidden",entry["rules"])
        self.assertEqual(evaluate(entry)["minViews"],1334)
        self.assertTrue(evaluate(entry)["review"])
        for patch in [dict(status="Paused"),dict(platforms="TikTok"),dict(title="30% Tier 1"),
                      dict(title="Crypto"),dict(youtube="")]:
            self.assertFalse(evaluate({**entry,**patch})["review"])

if __name__=="__main__":
    unittest.main()
