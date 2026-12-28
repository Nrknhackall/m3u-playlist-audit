import tempfile
import unittest
import json
from pathlib import Path
from m3u_playlist_audit import parse

class PlaylistTests(unittest.TestCase):
    def test_extinf_entry(self):
        result = parse("#EXTM3U\n#EXTINF:12.5,Artist - Title\nsong.mp3")
        item = result["entries"][0]
        self.assertEqual((item["durationSeconds"], item["title"], item["path"]), (12.5, "Artist - Title", "song.mp3"))
    def test_nonfinite_extinf_durations_are_reported_and_json_safe(self):
        result = parse("#EXTM3U\n#EXTINF:NaN,Unknown\na.mp3\n#EXTINF:Infinity,Unknown\nb.mp3")
        self.assertEqual([item["durationSeconds"] for item in result["entries"]], [None, None])
        self.assertEqual([issue["kind"] for issue in result["issues"]], ["invalid-extinf-duration", "invalid-extinf-duration"])
        json.dumps(result, allow_nan=False)

    def test_hls_duration_uses_ascii_non_negative_decimal_syntax(self):
        invalid = ("1e3", "1_000", "１２", "+5", "-2", "-1")
        for value in invalid:
            with self.subTest(value=value):
                result = parse(f"#EXTM3U\n#EXT-X-VERSION:3\n#EXTINF:{value},Title\nsegment.ts")
                self.assertIsNone(result["entries"][0]["durationSeconds"])
                self.assertEqual(result["issues"], [{"kind": "invalid-extinf-duration", "line": 3}])

    def test_hls_integer_and_decimal_durations_remain_valid(self):
        result = parse("#EXTM3U\n#EXT-X-VERSION:3\n#EXTINF:12,Whole\na.ts\n#EXTINF:0.5,Fraction\nb.ts")
        self.assertEqual([item["durationSeconds"] for item in result["entries"]], [12.0, 0.5])
        self.assertEqual(result["issues"], [])

    def test_legacy_unknown_duration_is_kept_for_non_hls_m3u(self):
        result = parse("#EXTM3U\n#EXTINF:-1,Live stream\nhttps://example.test/live")
        self.assertEqual(result["entries"][0]["durationSeconds"], -1.0)
        self.assertEqual(result["issues"], [])
    def test_entry_without_extinf(self):
        self.assertFalse(parse("#EXTM3U\nsong.mp3")["entries"][0]["hasExtinf"])
    def test_missing_header_and_dangling_extinf(self):
        result = parse("#EXTINF:4,Title")
        self.assertEqual([item["kind"] for item in result["issues"]], ["missing-header", "extinf-without-entry"])
    def test_consecutive_extinf_reports_discarded_metadata(self):
        result = parse("#EXTM3U\n#EXTINF:12,First\n#EXTINF:8,Second\nsong.mp3")
        self.assertEqual(result["entries"][0]["title"], "Second")
        self.assertEqual(result["issues"], [{"kind": "extinf-without-entry", "line": 2}])
    def test_check_local_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "ok.mp3").write_text("fixture")
            result = parse("#EXTM3U\nok.mp3\nmissing.mp3", root / "list.m3u", True)
            self.assertTrue(result["entries"][0]["exists"])
            self.assertEqual(result["issues"][0]["kind"], "missing-path")
    def test_remote_url_not_checked_as_file(self):
        result = parse("#EXTM3U\nhttps://example.test/song", Path("list.m3u"), True)
        self.assertEqual(result["issueCount"], 0)
        self.assertNotIn("exists", result["entries"][0])

    def test_windows_drive_path_is_checked_as_local(self):
        result = parse("#EXTM3U\nC:\\Media\\song.mp3", Path("list.m3u"), True)
        self.assertIn("exists", result["entries"][0])

if __name__ == "__main__": unittest.main()
