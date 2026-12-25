#!/usr/bin/env python3
"""从固件下载链接反查 ImmortalWrt 设备 target/subtarget/profile。

用法: parse-image-url.py <下载链接> <版本号如 25.12.2> <下载站地址>
输出: 仅 KEY=VALUE 行（可直接追加到 GITHUB_ENV），诊断信息走 stderr。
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
        die("无法获取设备索引 %s: %s" % (url, exc))


def main():
    if len(sys.argv) != 4:
        die("参数不足: parse-image-url.py <下载链接> <版本号> <下载站地址>")
    raw, expected_ver, base = sys.argv[1].strip(), sys.argv[2], sys.argv[3].rstrip("/")
    u = urlparse(raw)
    m = re.match(r"^/releases/([^/]+)/targets/([^/]+)/([^/]+)/([^/]+)$", u.path.rstrip("/"))

    if m:
        url_ver, target, subtarget, image_name = m.groups()
        if url_ver != expected_ver:
            die("链接版本 %s 与所选 version=%s 不一致，请把 version 改为该版本或复制对应版本的映像链接"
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
            die("映像文件名不在 %s 中: %s\n可用文件名示例:\n  %s" % (profiles_url, image_name, hint))
        pid = matched[0]
        print("::notice::从映像链接解析到设备 %s/%s/%s" % (target, subtarget, pid), file=sys.stderr)
    else:
        q = parse_qs(u.query)
        if all(k in q for k in ("version", "target", "id")):
            if q["version"][0] != expected_ver:
                die("链接版本 %s 与所选 version=%s 不一致" % (q["version"][0], expected_ver))
            parts = q["target"][0].split("/")
            if len(parts) != 2:
                die("分享链接 target 格式异常: %s" % q["target"][0])
            target, subtarget = parts
            pid = q["id"][0]
            profiles_url = "%s/releases/%s/targets/%s/%s/profiles.json" % (
                base, expected_ver, target, subtarget)
            profiles = fetch_json(profiles_url).get("profiles", {})
            if pid not in profiles:
                die("设备 id 不在 %s 中: %s" % (profiles_url, pid))
            print("::notice::从固件选择器链接解析到设备 %s/%s/%s" % (target, subtarget, pid),
                  file=sys.stderr)
        else:
            die("请粘贴固件选择器中「下载映像」的链接地址（如 https://downloads.immortalwrt.org/releases/25.12.2/targets/rockchip/armv8/immortalwrt-25.12.2-rockchip-armv8-friendlyarm_nanopi-r2s-ext4-sysupgrade.img.gz）")

    print("DEVICE_TARGET=%s" % target)
    print("DEVICE_SUBTARGET=%s" % subtarget)
    print("DEVICE_PROFILE=%s" % pid)
    print("DEVICE_LABEL=%s/%s/%s" % (target, subtarget, pid))
    print("DEVICE_SLUG=%s" % pid)
    if "file_size_limits" in profiles[pid]:
        print("HAS_FIXED_PARTITION=1")


if __name__ == "__main__":
    main()
