# M3U Playlist Audit

Inspect M3U/M3U8 header, `EXTINF` duration/title metadata, entry lines, and dangling metadata. An `EXTINF` record that is replaced by another `EXTINF` before an entry is reported as missing its entry. With `--check-paths`, relative local entries are checked against the playlist's directory and Windows drive paths are checked as local files; URLs are not fetched. No media is opened or played.

`EXTINF` durations must use ASCII decimal integer or decimal-point syntax. HLS playlist durations must be non-negative; the legacy generic M3U `-1` unknown-duration value is retained only when no `EXT-X` tags are present. Invalid and non-finite durations are reported and emitted as `null`, keeping the JSON report standards-compliant.

```powershell
python m3u_playlist_audit.py list.m3u8 --check-paths
```

Exit status is 0 with no issues, 1 when structural/path issues are found, and 2 for input errors. Requires Python 3.10+.

Run tests with `python -m unittest discover -s tests -v`.
