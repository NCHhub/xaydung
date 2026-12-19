#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
indexnow.py — GỬI URL lên IndexNow (Bing/Seznam/...) để index web x.aladdin.vn.

HƯỚNG DẪN 1 DÒNG:
  Khoá IndexNow là chuỗi hex (32 ký tự). Tạo tệp "<khoá>.txt" ở gốc site
  (gh-pages, ví dụ https://x.aladdin.vn/<khoá>.txt) rồi đặt secret
  INDEXNOW_KEY trong GitHub → Settings → Secrets and variables → Actions.
  Chạy: INDEXNOW_KEY="<hex>" python3 tools/indexnow.py

NẾU THIẾU KHOÁ: in cảnh báo + exit 0 (KHÔNG làm đỏ build).

ĐỌC URL (theo thứ tự):
  1. sitemap.xml (nếu tồn tại)
  2. Fallback: quét _blog/*.md + _portfolio/*.md + *.html ở gốc

0 phụ thuộc ngoài stdlib — urllib + xml.etree + json.
"""
import json, os, re, sys, urllib.request, urllib.error
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SITE_BASE = "https://x.aladdin.vn"
INDEXNOW_API = "https://api.indexnow.org/indexnow"

# ---------------------------------------------------------------- sitemap
def urls_from_sitemap(p: Path):
    urls = []
    try:
        tree = ET.parse(str(p))
    except Exception:
        return urls
    for loc in tree.iter("loc"):
        if loc.text:
            urls.append(loc.text.strip())
    return urls

# ---------------------------------------------------------------- fallback scan
def _slug(name: str) -> str:
    s = name.lower().replace("đ", "d").replace("Đ", "d")
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")

def urls_from_scan(root: Path):
    urls = [SITE_BASE + "/"]
    for d in ("_blog", "_portfolio"):
        folder = root / d
        if folder.exists():
            for f in sorted(folder.glob("*.md")):
                urls.append(f"{SITE_BASE}/{d}/{_slug(f.stem)}/")
    for f in sorted(root.glob("*.html")):
        urls.append(f"{SITE_BASE}/{_slug(f.stem)}.html")
    seen, out = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u)
            out.append(u)
    return out

def get_urls():
    sm = ROOT / "sitemap.xml"
    if sm.exists():
        urls = urls_from_sitemap(sm)
        if urls:
            return urls, "sitemap.xml"
    return urls_from_scan(ROOT), "fallback scan"

def main():
    key = os.environ.get("INDEXNOW_KEY", "").strip()
    if not key:
        print("⚠ INDEXNOW_KEY chưa được đặt — bỏ qua IndexNow (build vẫn xanh).")
        print("  Cách đặt: GitHub → Settings → Secrets and variables → Actions → INDEXNOW_KEY")
        print("  Tạo tệp <khoá>.txt ở gốc site: https://x.aladdin.vn/<khoá>.txt")
        return 0

    urls, source = get_urls()
    if not urls:
        print("⚠ Không tìm được URL nào (sitemap + scan đều rỗng) — bỏ qua.")
        return 0

    # IndexNow spec: POST JSON { key, urlList: [...] }
    payload = json.dumps({"key": key, "urlList": urls}).encode("utf-8")
    req = urllib.request.Request(
        INDEXNOW_API,
        data=payload,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        resp = urllib.request.urlopen(req, timeout=20)
        code = resp.getcode()
        body = resp.read().decode("utf-8", "replace")[:300]
        print(f"✅ IndexNow HTTP {code} — {len(urls)} URL từ {source}")
        if body:
            print(f"   response: {body}")
    except urllib.error.HTTPError as e:
        if e.code in (200, 202, 204):
            print(f"✅ IndexNow HTTP {e.code} — {len(urls)} URL từ {source}")
        else:
            print(f"⚠ IndexNow HTTP {e.code}: {e.reason} — {len(urls)} URL, không fail build.")
    except Exception as e:
        print(f"⚠ IndexNow lỗi (mạng/timeout): {e} — không fail build.")
    return 0

if __name__ == "__main__":
    sys.exit(main())
