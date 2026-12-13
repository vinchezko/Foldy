"""Uninstall must remove only what Foldy made, even when the shortcuts folder was moved somewhere shared (e.g. the Desktop)."""
import os, sys, tempfile, unittest
from unittest import mock
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from foldy import uninstaller
from foldy.render import SMART_FILE


def touch(*parts):
    p = os.path.join(*parts)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, "w").close()
    return p


class RemoveFoldyFiles(unittest.TestCase):
    def test_keeps_user_files(self):
        with tempfile.TemporaryDirectory() as d:
            foldy_lnk, user_lnk = touch(d, "Downloads.lnk"), touch(d, "Chrome.lnk")
            touch(d, "Icons", "0123456789abcdef.ico"); touch(d, "Icons", "0123456789-2.ico"); touch(d, "Icons", "styles.json")
            user_ico = touch(d, "Icons", "my-logo.ico")
            touch(d, "Smart", "Recent", SMART_FILE)
            user_note = touch(d, "notes.txt")
            descs = {foldy_lnk: "Foldy stack: C:\\Users\\me\\Downloads", user_lnk: "Google Chrome"}
            with mock.patch.object(uninstaller, "lnk_desc", lambda p: descs.get(p)):
                uninstaller.remove_foldy_files(d)
            self.assertFalse(os.path.exists(foldy_lnk))
            self.assertTrue(os.path.exists(user_lnk))
            self.assertTrue(os.path.exists(user_ico))
            self.assertTrue(os.path.exists(user_note))
            self.assertEqual(os.listdir(os.path.join(d, "Icons")), ["my-logo.ico"])
            self.assertFalse(os.path.exists(os.path.join(d, "Smart")))

    def test_removes_folder_when_only_foldy_files(self):
        with tempfile.TemporaryDirectory() as root:
            d = os.path.join(root, "Foldy")
            lnk = touch(d, "Work.lnk"); touch(d, "Icons", "abcdef0123.ico")
            with mock.patch.object(uninstaller, "lnk_desc", lambda p: "Foldy stack: X"):
                uninstaller.remove_foldy_files(d)
            self.assertFalse(os.path.exists(d))

    def test_unreadable_shortcut_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            lnk = touch(d, "Broken.lnk")
            with mock.patch.object(uninstaller, "lnk_desc", lambda p: None):
                uninstaller.remove_foldy_files(d)
            self.assertTrue(os.path.exists(lnk))


if __name__ == "__main__":
    unittest.main()
