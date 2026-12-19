#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""youtube-updater.py — cập nhật video mới nhất kênh YouTube lên youtube.json.
Nguồn: RSS công khai của kênh (không cần API key). Mới nhất đứng đầu.
Chạy: python3 tools/youtube-updater.py (từ repo root)
"""
import datetime, json, os, subprocess, sys, urllib.request
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT_FILE = os.path.join(ROOT, "youtube.json")
CHANNEL_ID = "UCAZU1ZQwu-UGgIWMBMckLzA"
CHANNEL_NAME = "Nguyen Cao Hai Channel"
CHANNEL_URL = "https://www.youtube.com/@NguyenCaoHaiChannel"
FEED = f"https://www.youtube.com/feeds/videos.xml?channel_id={CHANNEL_ID}"
MAX_ITEMS = 12
NS = {"atom": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def fetch():
    req = urllib.request.Request(FEED, headers={"User-Agent": "Mozilla/5.0"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
    items = []
    for e in root.findall("atom:entry", NS):
        vid = (e.findtext("yt:videoId", default="", namespaces=NS) or "").strip()
        title = (e.findtext("atom:title", default="", namespaces=NS) or "").strip()
        pub = e.findtext("atom:published", default="", namespaces=NS) or ""
        if not vid or not title:
            continue
        items.append({
            "id": vid,
            "title": title,
            "published": pub[:10],
            "link": f"https://www.youtube.com/watch?v={vid}",
            "thumbnail": f"https://i.ytimg.com/vi/{vid}/hqdefault.jpg",
        })
    items.sort(key=lambda x: x["published"], reverse=True)
    return items[:MAX_ITEMS]


def main():
    try:
        items = fetch()
    except Exception as e:
        print(f"Lỗi feed YouTube: {e} — giữ nguyên youtube.json", file=sys.stderr)
        return 0
    if not items:
        print("Feed YouTube rỗng — giữ nguyên youtube.json", file=sys.stderr)
        return 0
    old_text = open(OUT_FILE, encoding="utf-8").read() if os.path.exists(OUT_FILE) else ""
    try:
        old_items = json.loads(old_text).get("items", [])
    except Exception:
        old_items = []
    if old_items == items:
        print("Không có video mới — bỏ qua.")
        return 0
    data = {
        "updated": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
        "channel": CHANNEL_NAME,
        "channel_url": CHANNEL_URL,
        "items": items,
    }
    with open(OUT_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    subprocess.run(["git", "add", "youtube.json"], cwd=ROOT, check=True)
    subprocess.run(["git", "commit", "-m", f"youtube-updater: {len(items)} video mới nhất lên đầu"], cwd=ROOT, check=True)
    subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=ROOT, check=False)
    subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=True)
    print(f"Đã cập nhật {len(items)} video + push OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
