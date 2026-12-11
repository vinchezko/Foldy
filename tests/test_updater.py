"""Tests for the self-updater's decisions (stdlib unittest: run with `python -m unittest discover tests`)."""
import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from foldy import updater
from foldy.constants import REPO

URL = f"https://github.com/{REPO}/releases/download/v9.9.9/Foldy.exe"


def release(**kw):
    d = {"tag_name": "v9.9.9", "body": "notes", "html_url": "page",
         "assets": [{"name": "Foldy.exe", "browser_download_url": URL, "size": 123, "digest": "sha256:ABC"}]}
    d.update(kw)
    return d


class Versions(unittest.TestCase):
    def test_parse(self):
        self.assertEqual(updater.parse_version("v1.2.3-beta"), (1, 2, 3, 0))
        self.assertEqual(updater.parse_version("garbage"), (0, 0, 0, 0))
        self.assertEqual(updater.parse_version(None), (0, 0, 0, 0))

    def test_newer(self):
        self.assertTrue(updater.is_newer("1.10.0", "1.9.9"))      # numeric, not string, comparison
        self.assertFalse(updater.is_newer("1.4.0", "1.4.0"))
        self.assertFalse(updater.is_newer("junk", "1.0.0"))


class Assets(unittest.TestCase):
    def test_prefers_foldy_exe(self):
        other = {"name": "Other.exe", "browser_download_url": URL.replace("Foldy", "Other")}
        main = {"name": "Foldy.exe", "browser_download_url": URL}
        self.assertIs(updater.pick_asset([other, main]), main)

    def test_rejects_foreign_host(self):
        self.assertIsNone(updater.pick_asset([{"name": "Foldy.exe", "browser_download_url": "https://evil.example/Foldy.exe"}]))
        self.assertIsNone(updater.pick_asset([{"name": "Foldy.zip", "browser_download_url": URL}]))


class Release(unittest.TestCase):
    def test_parse(self):
        r = updater.parse_release(release())
        self.assertEqual((r["version"], r["url"], r["size"], r["sha256"]), ("9.9.9", URL, 123, "abc"))

    def test_skips_draft_and_prerelease(self):
        self.assertIsNone(updater.parse_release(release(draft=True)))
        self.assertIsNone(updater.parse_release(release(prerelease=True)))
        self.assertIsNone(updater.parse_release(release(tag_name="")))
        self.assertIsNone(updater.parse_release("not a dict"))

    def test_download_refuses_foreign_url(self):
        with self.assertRaises(OSError):
            updater.download({"url": "https://evil.example/x.exe"}, "unused", lambda *a: None)


if __name__ == "__main__":
    unittest.main()
