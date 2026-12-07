#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Download an HLS (m3u8) stream by fetching segments with curl and decrypting
AES-128 locally, then remuxing to mp4.

Why not `ffmpeg -i <m3u8>`: on some playback sites ffmpeg's HLS demuxer stalls
without failing -- the process stays alive, logs `Opening 'crypto+https://...'`
for the first segment, then reads and writes nothing (`/proc/<pid>/io` shows 0)
and no output file ever appears. The same segments fetch fine one by one with
curl. So: curl each segment, decrypt with openssl, concatenate, remux.
Every step is individually checkable, so a failure points at one segment.

Handles AES-128 (with or without an explicit IV attribute) and unencrypted
playlists, plus relative segment / key URLs.

Usage:
    python3 hls_aes_download.py \\
        --m3u8 "https://host/api/play/<id>/1.m3u8?t=<token>" \\
        --referer "https://host/watch/details/<id>.html" \\
        --out ep01.mp4

Get the m3u8 URL from a real browser: start playback, then read
`performance.getEntriesByType('resource')` and keep entries matching `m3u8`.
Tokens are usually short-lived -- capture and download in the same session.
"""

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36")


def curl(url, out, referer, retries=4, timeout=90):
    """Fetch url into out. Returns bytes written; raises on failure."""
    cmd = [
        "curl", "-s", "-L",
        "--retry", str(retries), "--retry-delay", "2", "--retry-all-errors",
        "-m", str(timeout),
        "-A", UA, "-H", "Referer: " + referer,
        url, "-o", str(out), "-w", "%{http_code}",
    ]
    r = subprocess.run(cmd, capture_output=True, text=True)
    code = (r.stdout or "").strip()
    size = out.stat().st_size if out.exists() else 0
    if code != "200" or size == 0:
        raise RuntimeError("HTTP %s size=%d url=%s" % (code, size, url[:120]))
    return size


def parse_key(text):
    """Return (key_uri_or_None, iv_hex) from the playlist's EXT-X-KEY line."""
    m = re.search(r'#EXT-X-KEY:(.*)', text)
    if not m:
        return None, "0" * 32
    line = m.group(1)
    if "METHOD=NONE" in line:
        return None, "0" * 32
    uri = re.search(r'URI="([^"]+)"', line)
    iv = re.search(r'IV=0x([0-9A-Fa-f]+)', line)
    key_uri = uri.group(1) if uri else None
    iv_hex = iv.group(1).lower().rjust(32, "0") if iv else "0" * 32
    return key_uri, iv_hex


def main():
    ap = argparse.ArgumentParser(
        description="HLS (m3u8) downloader with local AES-128 decryption")
    ap.add_argument("--m3u8", required=True, help="full m3u8 URL, token included")
    ap.add_argument("--out", required=True, help="output .mp4 path")
    ap.add_argument("--referer", required=True, help="detail page URL, sent as Referer")
    ap.add_argument("--keep", action="store_true",
                    help="keep the intermediate segment directory")
    ap.add_argument("--workdir", default=None,
                    help="where to build the temp dir (default: system temp)")
    args = ap.parse_args()

    out = Path(args.out)
    base = args.m3u8.rsplit("/", 1)[0] + "/"
    work = Path(tempfile.mkdtemp(prefix="hlsdl_", dir=args.workdir))
    print("work dir: %s" % work)

    # 1) playlist
    pl = work / "index.m3u8"
    n = curl(args.m3u8, pl, args.referer)
    text = pl.read_text(encoding="utf-8", errors="ignore")
    print("[1] playlist %dB" % n)

    segs = [urllib.parse.urljoin(base, s) for s in text.splitlines()
            if s and not s.startswith("#")]
    if not segs:
        print("ERROR: no segments in playlist (paywall? token expired?)")
        return 2

    # 2) key
    key_uri, iv_hex = parse_key(text)
    key_hex = None
    if key_uri:
        kf = work / "key.bin"
        kn = curl(urllib.parse.urljoin(base, key_uri), kf, args.referer)
        if kn != 16:
            print("ERROR: AES key is %d bytes, expected 16" % kn)
            return 2
        key_hex = kf.read_bytes().hex()
        print("[2] AES-128 key 16B OK")
    else:
        print("[2] playlist is not encrypted")

    print("[3] %d segments, downloading sequentially" % len(segs))
    parts = []
    for i, u in enumerate(segs):
        raw = work / ("seg_%04d.enc" % i)
        try:
            curl(u, raw, args.referer)
        except Exception as e:
            print("ERROR: segment %d failed: %s" % (i, e))
            return 3
        if key_hex is None:
            parts.append(raw)
        else:
            dec = work / ("seg_%04d.ts" % i)
            r = subprocess.run(
                ["openssl", "aes-128-cbc", "-d", "-K", key_hex, "-iv", iv_hex,
                 "-in", str(raw), "-out", str(dec)],
                capture_output=True, text=True)
            if r.returncode != 0 or not dec.exists() or dec.stat().st_size == 0:
                print("ERROR: segment %d decrypt failed: %s" % (i, r.stderr[:160]))
                return 3
            parts.append(dec)
        if (i + 1) % 10 == 0 or i + 1 == len(segs):
            print("    %d/%d" % (i + 1, len(segs)))

    # 3) concat
    joined = work / "joined.ts"
    with joined.open("wb") as w:
        for p in parts:
            w.write(p.read_bytes())
    print("[4] joined %.1f MB" % (joined.stat().st_size / 1024 / 1024))

    # 4) remux
    r = subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-i", str(joined),
         "-c", "copy", "-bsf:a", "aac_adtstoasc", str(out)],
        capture_output=True, text=True)
    if r.returncode != 0:
        print("ERROR: remux failed: %s" % r.stderr[:240])
        return 4

    # 5) verify -- duration is the only reliable completeness check
    probe = subprocess.run(
        ["ffprobe", "-v", "error",
         "-show_entries", "format=duration,size",
         "-show_entries", "stream=codec_type,codec_name,width,height",
         "-of", "default=nw=1", str(out)],
        capture_output=True, text=True)
    info = probe.stdout.strip()
    print("[5] done -> %s" % out)
    print(info)
    if "duration=" not in info:
        print("WARNING: ffprobe reports no duration -- suspect missing segments")
    print("CHECK: duration must match the site's stated episode length.")

    if not args.keep:
        shutil.rmtree(work, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
