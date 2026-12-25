#!/usr/bin/env python3
"""Resolve ImmortalWrt device target/subtarget/profile from a firmware download URL.

Usage: parse-image-url.py <image_url> <version, e.g. 25.12.2> <downloads_base_url>
Output: KEY=VALUE lines only (appendable to GITHUB_ENV); diagnostics go to stderr.
"""
import json
import re
import sys
from urllib.parse import parse_qs, urlparse
from urllib.request import urlopen


def die(msg):
    print("::error::" + msg, file=sys.stderr)
    sys.exit(1)


def fetch_json(url):
    try:
        with urlopen(url, timeout=30) as resp:
            return json.load(resp)
    except Exception as exc:
        die("Could not fetch device index %s: %s" % (url, exc))


def main():
    if len(sys.argv) != 4:
        die("Missing arguments: parse-image-url.py <image_url> <version> <downloads_base_url>")
    raw, expected_ver, base = sys.argv[1].strip(), sys.argv[2], sys.argv[3].rstrip("/")
    u = urlparse(raw)
    m = re.match(r"^/releases/([^/]+)/targets/([^/]+)/([^/]+)/([^/]+)$", u.path.rstrip("/"))

    if m:
        url_ver, target, subtarget, image_name = m.groups()
        if url_ver != expected_ver:
            die("URL version %s does not match selected version=%s; select that version or copy the image link for the selected version"
                % (url_ver, expected_ver))
        profiles_url = "%s/releases/%s/targets/%s/%s/profiles.json" % (
            base, expected_ver, target, subtarget)
        profiles = fetch_json(profiles_url).get("profiles", {})
        matched = [pid for pid, info in profiles.items()
                   if any(im.get("name") == image_name for im in info.get("images", []))]
        if len(matched) != 1:
            names = sorted({im.get("name") for info in profiles.values()
                            for im in info.get("images", []) if im.get("name")})
            hint = "\n  ".join(names[:10])
            die("Image filename not found in %s: %s\nAvailable filenames (sample):\n  %s" % (profiles_url, image_name, hint))
        pid = matched[0]
        print("::notice::Resolved device %s/%s/%s from image URL" % (target, subtarget, pid), file=sys.stderr)
    else:
        q = parse_qs(u.query)
        if all(k in q for k in ("version", "target", "id")):
            if q["version"][0] != expected_ver:
                die("Link version %s does not match selected version=%s" % (q["version"][0], expected_ver))
            parts = q["target"][0].split("/")
            if len(parts) != 2:
                die("Malformed target in share link: %s" % q["target"][0])
            target, subtarget = parts
            pid = q["id"][0]
            profiles_url = "%s/releases/%s/targets/%s/%s/profiles.json" % (
                base, expected_ver, target, subtarget)
            profiles = fetch_json(profiles_url).get("profiles", {})
            if pid not in profiles:
                die("Device id not found in %s: %s" % (profiles_url, pid))
            print("::notice::Resolved device %s/%s/%s from Firmware Selector link" % (target, subtarget, pid),
                  file=sys.stderr)
        else:
            die("Please paste a firmware download URL from the Firmware Selector Download Firmware section (e.g. https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-r2s-ext4-sysupgrade.img.gz)")

    print("DEVICE_TARGET=%s" % target)
    print("DEVICE_SUBTARGET=%s" % subtarget)
    print("DEVICE_PROFILE=%s" % pid)
    print("DEVICE_LABEL=%s/%s/%s" % (target, subtarget, pid))
    print("DEVICE_SLUG=%s" % pid)
    if "file_size_limits" in profiles[pid]:
        print("HAS_FIXED_PARTITION=1")


if __name__ == "__main__":
    main()
