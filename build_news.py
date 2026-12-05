import html, os, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

FEEDS = {
    "Tech": {
        "Hacker News": "https://hnrss.org/frontpage",
        "TechCrunch": "https://techcrunch.com/feed/",
        "The Verge": "https://www.theverge.com/rss/index.xml",
        "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
    },
    "Engineering": {
        "IEEE Spectrum": "https://spectrum.ieee.org/feeds/feed.rss",
        "Hackaday": "https://hackaday.com/blog/feed/",
        "Interesting Engineering": "https://interestingengineering.com/feed",
    },
    "World": {
        "BBC World": "http://feeds.bbci.co.uk/news/world/rss.xml",
        "Al Jazeera": "https://www.aljazeera.com/xml/rss/all.xml",
        "The Hindu": "https://www.thehindu.com/news/international/feeder/default.rss",
    },
    "India & Startups": {
        "Inc42": "https://inc42.com/feed/",
        "YourStory": "https://yourstory.com/feed",
        "ET Tech": "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms",
    },
}
PER_FEED = 12
ATOM = "{http://www.w3.org/2005/Atom}"
MIN = datetime.min.replace(tzinfo=timezone.utc)

def parse_date(s):
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return None
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)

def fetch(item):
    cat, name, url = item
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 personal-news-reader"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        for e in (root.iter("item") if root.tag != ATOM + "feed" else root.iter(ATOM + "entry")):
            title = (e.findtext("title") or e.findtext(ATOM + "title") or "").strip()
            link = (e.findtext("link") or "").strip()
            if not link:
                l = e.find(ATOM + "link")
                link = l.get("href", "") if l is not None else ""
            date = parse_date(e.findtext("pubDate") or e.findtext(ATOM + "updated") or e.findtext(ATOM + "published") or "")
            if title and link.startswith(("http://", "https://")):
                out.append((cat, name, title, link, date))
    except Exception as ex:
        print(f"skip {name}: {ex}")
    out.sort(key=lambda x: x[4] or MIN, reverse=True)
    return out[:PER_FEED]

def main():
    jobs = [(c, n, u) for c, f in FEEDS.items() for n, u in f.items()]
    with ThreadPoolExecutor(8) as ex:
        items = [i for r in ex.map(fetch, jobs) for i in r]
    sections = []
    for cat in FEEDS:
        rows = sorted((i for i in items if i[0] == cat), key=lambda x: x[4] or MIN, reverse=True)
        lis = "".join(
            f'<li data-ts="{int(d.timestamp()) if d else 0}"><a href="{html.escape(l)}" target="_blank" rel="noopener">{html.escape(t)}</a>'
            f'<small>{html.escape(n)} <time></time></small></li>' for _, n, t, l, d in rows)
        sections.append(f'<section><h2>{html.escape(cat)}</h2><ul>{lis or "<li>No items fetched.</li>"}</ul></section>')
    now = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    page = PAGE.replace("{{SECTIONS}}", "".join(sections)).replace("{{NOW}}", now)
    os.makedirs("docs", exist_ok=True)
    open("docs/index.html", "w", encoding="utf-8").write(page)
    print(f"wrote {len(items)} items")

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="1800"><title>My Newsroom</title>
<style>
:root{--bg:#f3f5f7;--ink:#14202b;--mute:#5d6b78;--line:#d5dce2;--acc:#0b6e8a;--card:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#10171d;--ink:#e6edf2;--mute:#8d9ba7;--line:#26323c;--acc:#5cc3de;--card:#17212a}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.45 system-ui,sans-serif}
header{padding:22px 18px 8px;max-width:1200px;margin:auto}
h1{font:700 1.7rem/1.1 Georgia,serif;margin:0}header p{color:var(--mute);margin:4px 0 12px;font-size:.9rem}
#q{width:100%;max-width:420px;padding:10px 12px;border:1px solid var(--line);border-radius:8px;background:var(--card);color:var(--ink);font:inherit}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:18px;max-width:1200px;margin:auto;padding:12px 18px 40px}
section{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:6px 16px 10px}
h2{font:700 1.05rem Georgia,serif;color:var(--acc);margin:12px 0 4px}
ul{list-style:none;margin:0;padding:0}li{padding:10px 0;border-top:1px solid var(--line)}li:first-child{border:0}
a{color:var(--ink);text-decoration:none;font-weight:600}a:hover,a:focus-visible{color:var(--acc);text-decoration:underline}
small{display:block;color:var(--mute);margin-top:2px}
</style></head><body>
<header><h1>My Newsroom</h1><p>Updated {{NOW}}. Refreshes itself every 30 minutes.</p>
<input id="q" type="search" placeholder="Filter headlines" aria-label="Filter headlines"></header>
<main>{{SECTIONS}}</main>
<script>
function ago(ts){if(!ts)return"";var m=(Date.now()/1000-ts)/60;
return m<60?Math.max(1,Math.round(m))+" min ago":m<1440?Math.round(m/60)+" h ago":Math.round(m/1440)+" d ago"}
document.querySelectorAll("li[data-ts]").forEach(function(li){li.querySelector("time").textContent=ago(+li.dataset.ts)});
document.getElementById("q").addEventListener("input",function(e){var v=e.target.value.toLowerCase();
document.querySelectorAll("li").forEach(function(li){li.hidden=v&&!li.textContent.toLowerCase().includes(v)})});
</script></body></html>"""

if __name__ == "__main__":
    main()
