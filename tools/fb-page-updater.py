#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""fb-page-updater.py — lấy bài MỚI NHẤT từ fanpage của anh Hải qua Facebook Graph API.
Cần secret FB_PAGE_TOKEN (page access token) trong GitHub Actions.
Thiếu token → cảnh báo + exit 0, giữ nguyên page-posts.json.
Chạy: python3 tools/fb-page-updater.py
"""
import datetime, json, os, subprocess, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_FILE = ROOT / "page-posts.json"

# page_key:page_id:page_name — đổi được bằng env FB_PAGES
DEFAULT_PAGES = [
    ("P1", "154574347747721", "Nguyễn Cao Hải"),
    ("P2", "942385972284848", "KTS Nguyễn Cao Hải và Cộng sự"),
    ("P3", "164516206749298", "25 năm Xây nhà trọn gói Hà Nội"),
]
MAX_KEEP = 30


def pages_from_env():
    raw = (os.environ.get("FB_PAGES") or "").strip()
    if not raw:
        return DEFAULT_PAGES
    out = []
    for part in raw.split(","):
        bits = [b.strip() for b in part.split(":")]
        if len(bits) >= 2 and bits[0] and bits[1]:
            out.append((bits[0].upper(), bits[1], bits[2] if len(bits) > 2 else bits[0]))
    return out or DEFAULT_PAGES


def api(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    return json.loads(urllib.request.urlopen(req, timeout=25).read().decode("utf-8"))


def fetch_page(token, page_id, page_key, page_name):
    q = urllib.parse.urlencode({
        "fields": "id,message,created_time,permalink_url,full_picture",
        "limit": "10",
        "access_token": token,
    })
    data = api(f"https://graph.facebook.com/v21.0/{page_id}/posts?{q}")
    out = []
    for p in data.get("data", []):
        msg = (p.get("message") or "").strip()
        url = (p.get("permalink_url") or p.get("id") or "").strip()
        if not msg or not url:
            continue
        lines = [l.strip() for l in msg.splitlines() if l.strip()]
        title = (lines[0] if lines else msg)[:120]
        out.append({
            "page": page_key,
            "page_name": page_name,
            "title": title,
            "hook": "",
            "body": msg[:1200],
            "steps": [],
            "image": p.get("full_picture") or "",
            "post_url": url,
            "ts": (p.get("created_time") or "")[:10],
        })
    return out


def token_map(default_token):
    """FB_PAGE_TOKENS = JSON {"P1":"EAA...","P2":"...","P3":"..."}; không có thì dùng FB_PAGE_TOKEN cho mọi page."""
    raw = (os.environ.get("FB_PAGE_TOKENS") or "").strip()
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, dict):
                return {k.upper(): v for k, v in data.items() if v}
        except Exception as e:
            print(f"⚠ FB_PAGE_TOKENS không phải JSON hợp lệ: {e}", file=sys.stderr)
    return {k: default_token for k, _, _ in pages_from_env()} if default_token else {}


def main():
    default_token = (os.environ.get("FB_PAGE_TOKEN") or "").strip()
    tokens = token_map(default_token)
    if not tokens:
        print("⚠ Thiếu secret FB_PAGE_TOKEN / FB_PAGE_TOKENS — giữ nguyên page-posts.json (bỏ qua).", file=sys.stderr)
        return 0
    try:
        old = json.loads(OUT_FILE.read_text(encoding="utf-8"))
    except Exception:
        old = {"items": []}
    old_items = old.get("items", [])
    seen_url = {i.get("post_url") for i in old_items if i.get("post_url")}
    seen_title = {(i.get("title") or "").strip().lower() for i in old_items}
    fresh = []
    for key, pid, name in pages_from_env():
        token = tokens.get(key)
        if not token:
            print(f"⚠ Thiếu token cho {key} — bỏ qua page này.", file=sys.stderr)
            continue
        try:
            for it in fetch_page(token, pid, key, name):
                if it["post_url"] in seen_url or it["title"].strip().lower() in seen_title:
                    continue
                seen_url.add(it["post_url"])
                seen_title.add(it["title"].strip().lower())
                fresh.append(it)
        except Exception as e:
            print(f"⚠ Lỗi Graph API {key} ({pid}): {e}", file=sys.stderr)
    if not fresh:
        print("Không có bài fanpage mới.")
        return 0
    items = old_items + fresh
    items.sort(key=lambda p: (p.get("ts") or "0000-00-00"), reverse=True)
    items = items[:MAX_KEEP]
    data = {
        "updated": datetime.datetime.now().strftime("%d/%m/%Y %H:%M"),
        "source": old.get("source", "Fanpage Hải & Cộng sự (P1/P2/P3) — bài đã đăng thật"),
        "count": len(items),
        "items": items,
    }
    OUT_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    subprocess.run(["git", "add", "page-posts.json"], cwd=ROOT, check=True)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode == 0:
        return 0
    subprocess.run(["git", "commit", "-m", f"fb-page-updater: +{len(fresh)} bài fanpage mới"], cwd=ROOT, check=True)
    subprocess.run(["git", "pull", "--rebase", "--autostash", "origin", "main"], cwd=ROOT, check=False)
    subprocess.run(["git", "push", "origin", "main"], cwd=ROOT, check=True)
    print(f"Đã thêm {len(fresh)} bài fanpage mới + push OK.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
