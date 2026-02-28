#!/usr/bin/env python3
"""
Istio Daily News Checker
=========================
Run daily via cron. Checks if any news was published TODAY from the Istio RSS feed.

Usage:
  python3 fetch-notifications.py                  # check and print
  python3 fetch-notifications.py --json           # output as JSON

Cron (run daily at 9 AM UTC):
  0 9 * * * /usr/bin/python3 /path/to/fetch-notifications.py >> /var/log/istio-checker.log 2>&1

Zero external dependencies — Python 3.9+ standard library only.
"""

import argparse
import json
import re
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.request import Request, urlopen

# ── Config ──────────────────────────────────────────────────────────────────

ISTIO_NEWS_FEED = "https://istio.io/latest/news/feed.xml"
# TODAY = datetime.now(timezone.utc).strftime("%Y-%m-%d")
TODAY = "2025-12-22"


# ── HTTP helper ─────────────────────────────────────────────────────────────

def fetch(url, accept="application/xml"):
    headers = {"User-Agent": "IstioChecker/1.0", "Accept": accept}
    req = Request(url, headers=headers)
    with urlopen(req, timeout=30) as resp:
        return resp.read().decode("utf-8")


# ── Source: News (Istio RSS Feed) ──────────────────────────────────────────

def check_news_from_rss():
    """Get news items published today from Istio's RSS feed."""
    try:
        xml_str = fetch(ISTIO_NEWS_FEED)
    except Exception as e:
        print(f"[WARN] RSS feed fetch failed: {e}", file=sys.stderr)
        return []

    results = []
    try:
        root = ET.fromstring(xml_str)

        for item in root.findall(".//item"):
            title = (item.findtext("title") or "").strip()
            link = (item.findtext("link") or "").strip()
            pub_date_str = (item.findtext("pubDate") or "").strip()
            description = (item.findtext("description") or "").strip()

            if not pub_date_str:
                continue

            try:
                pub_date = parsedate_to_datetime(pub_date_str)
                item_date = pub_date.strftime("%Y-%m-%d")
            except Exception:
                continue

            if item_date != TODAY:
                continue

            clean_desc = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", description)).strip()

            results.append({
                "title": title,
                "url": link,
                "published_at": pub_date_str,
                "summary": clean_desc[:500] if clean_desc else "",
            })

    except ET.ParseError as e:
        print(f"[WARN] RSS XML parse error: {e}", file=sys.stderr)

    return results


# ── Output Formatters ──────────────────────────────────────────────────────

def print_text(news):
    if not news:
        print(f"[{TODAY}] Nothing new from Istio today.")
        return

    print(f"\n{'='*60}")
    print(f"  ISTIO NEWS — {TODAY}")
    print(f"{'='*60}")
    print(f"\n  NEWS ({len(news)})")
    print(f"  {'-'*40}")

    for n in news:
        print(f"\n  Title   : {n['title']}")
        print(f"  URL     : {n['url']}")
        if n.get("summary"):
            print(f"  Summary : {n['summary'][:200]}")

    print(f"\n{'='*60}\n")


def output_json(news):
    print(json.dumps({
        "date": TODAY,
        "has_updates": bool(news),
        "news": news,
    }, indent=2))


# ── Main ───────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="Check for Istio news published today via RSS feed")
    parser.add_argument("--json", action="store_true", help="Output as JSON")
    args = parser.parse_args()

    news = check_news_from_rss()

    if args.json:
        output_json(news)
    else:
        print_text(news)

    sys.exit(1 if news else 0)


if __name__ == "__main__":
    main()
