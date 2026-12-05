"""Fetches RSS/Atom feeds and writes docs/index.html. Standard library only."""
import html, json, os, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

# Edit this list to add or remove categories and sources.
FEEDS = {
    "Computer Science & AI": {
        "Hacker News": "https://hnrss.org/frontpage",
        "Ars Technica": "https://feeds.arstechnica.com/arstechnica/index",
        "MIT Technology Review": "https://www.technologyreview.com/feed/",
        "InfoQ": "https://feed.infoq.com/",
        "VentureBeat": "https://venturebeat.com/feed/",
        "The Register": "https://www.theregister.com/headlines.atom",
        "The New Stack": "https://thenewstack.io/feed/",
        "Google AI Blog": "https://blog.google/technology/ai/rss/",
        "arXiv AI": "https://rss.arxiv.org/rss/cs.AI",
    },
    "Silicon Valley": {
        "TechCrunch": "https://techcrunch.com/feed/",
        "The Verge": "https://www.theverge.com/rss/index.xml",
        "Wired": "https://www.wired.com/feed/rss",
        "Engadget": "https://www.engadget.com/rss.xml",
        "Techmeme": "https://www.techmeme.com/feed.xml",
        "ZDNet": "https://www.zdnet.com/news/rss.xml",
    },
    "China & Asia": {
        "SCMP Tech": "https://www.scmp.com/rss/36/feed",
        "TechNode": "https://technode.com/feed/",
        "KrASIA": "https://kr-asia.com/feed",
        "Nikkei Asia": "https://asia.nikkei.com/rss/feed/nar",
        "Rest of World": "https://restofworld.org/feed/",
    },
    "India Tech": {
        "Inc42": "https://inc42.com/feed/",
        "YourStory": "https://yourstory.com/feed",
        "MediaNama": "https://www.medianama.com/feed/",
        "ET Tech": "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms",
        "Analytics India": "https://analyticsindiamag.com/feed/",
    },
    "Electrical & Power": {
        "IEEE Spectrum": "https://spectrum.ieee.org/feeds/feed.rss",
        "Power Engineering": "https://www.power-eng.com/feed/",
        "Utility Dive": "https://www.utilitydive.com/feeds/news/",
    },
    "ECE & Semiconductors": {
        "EE Times": "https://www.eetimes.com/feed/",
        "Electronics Weekly": "https://www.electronicsweekly.com/feed/",
        "Semiconductor Engineering": "https://semiengineering.com/feed/",
        "Hackaday": "https://hackaday.com/blog/feed/",
        "Tom's Hardware": "https://www.tomshardware.com/feeds/all",
        "Embedded.com": "https://www.embedded.com/feed/",
    },
    "Robotics & Automation": {
        "The Robot Report": "https://www.therobotreport.com/feed/",
        "Robohub": "https://robohub.org/feed/",
        "Engineering.com": "https://www.engineering.com/feed/",
    },
    "Mechanical & Manufacturing": {
        "Interesting Engineering": "https://interestingengineering.com/feed",
        "New Atlas": "https://newatlas.com/index.rss",
        "Phys.org Engineering": "https://phys.org/rss-feed/technology-news/engineering/",
        "The Engineer": "https://www.theengineer.co.uk/rss",
        "3DPrint.com": "https://3dprint.com/feed/",
    },
    "Automotive & EV": {
        "Electrek": "https://electrek.co/feed/",
        "InsideEVs": "https://insideevs.com/rss/news/all/",
    },
    "Civil & Construction": {
        "Construction Dive": "https://www.constructiondive.com/feeds/news/",
        "New Civil Engineer": "https://www.newcivilengineer.com/rss/",
        "ArchDaily": "https://www.archdaily.com/feed",
        "Dezeen": "https://www.dezeen.com/feed/",
    },
    "Metallurgy & Materials": {
        "ScienceDaily Materials": "https://www.sciencedaily.com/rss/matter_energy/materials_science.xml",
        "Phys.org Nanotech": "https://phys.org/rss-feed/nanotech-news/",
        "Mining.com": "https://www.mining.com/feed/",
        "MetalMiner": "https://agmetalminer.com/feed/",
    },
    "Chemical & Biotech": {
        "Phys.org Chemistry": "https://phys.org/rss-feed/chemistry-news/",
        "Fierce Biotech": "https://www.fiercebiotech.com/rss/xml",
        "Labiotech": "https://www.labiotech.eu/feed/",
    },
    "Energy & Climate": {
        "CleanTechnica": "https://cleantechnica.com/feed/",
        "Canary Media": "https://www.canarymedia.com/rss.rss",
        "Renewable Energy World": "https://www.renewableenergyworld.com/feed/",
    },
    "Aerospace & Space": {
        "SpaceNews": "https://spacenews.com/feed/",
        "NASA": "https://www.nasa.gov/rss/dyn/breaking_news.rss",
        "Space.com": "https://www.space.com/feeds/all",
    },
    "Cybersecurity": {
        "Krebs on Security": "https://krebsonsecurity.com/feed/",
        "BleepingComputer": "https://www.bleepingcomputer.com/feed/",
        "The Hacker News": "https://feeds.feedburner.com/TheHackersNews",
        "Schneier": "https://www.schneier.com/feed/atom/",
    },
    "Telecom & Networking": {
        "Light Reading": "https://www.lightreading.com/rss.xml",
        "Fierce Network": "https://www.fierce-network.com/rss/xml",
    },
    "Research & Science": {
        "Phys.org Tech": "https://phys.org/rss-feed/technology-news/",
        "ScienceDaily Tech": "https://www.sciencedaily.com/rss/top/technology.xml",
        "Nature": "https://www.nature.com/nature.rss",
    },
}
PER_FEED = 10
ATOM = "{http://www.w3.org/2005/Atom}"

def parse_date(s):
    try:
        d = parsedate_to_datetime(s)
    except Exception:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except Exception:
            return 0
    return int((d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp())

def fetch(job):
    cat, name, url = job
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
            ts = parse_date(e.findtext("pubDate") or e.findtext(ATOM + "updated") or e.findtext(ATOM + "published") or "")
            if title and link.startswith(("http://", "https://")):
                out.append({"c": cat, "s": name, "t": html.unescape(title), "l": link, "d": ts})
    except Exception as ex:
        print(f"skip {name}: {ex}")
    out.sort(key=lambda x: x["d"], reverse=True)
    return out[:PER_FEED]

def main():
    jobs = [(c, n, u) for c, f in FEEDS.items() for n, u in f.items()]
    with ThreadPoolExecutor(10) as ex:
        items = [i for r in ex.map(fetch, jobs) for i in r]
    data = json.dumps({"cats": list(FEEDS), "items": items}, ensure_ascii=False).replace("<", "\\u003c")
    now = datetime.now(timezone.utc).strftime("%d %b %Y, %H:%M UTC")
    page = PAGE.replace("{{DATA}}", data).replace("{{NOW}}", now)
    os.makedirs("docs", exist_ok=True)
    open("docs/index.html", "w", encoding="utf-8").write(page)
    print(f"wrote {len(items)} items")

PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="refresh" content="600"><title>My Newsroom</title>
<style>
:root{--bg:#f3f5f7;--ink:#14202b;--mute:#5d6b78;--line:#d5dce2;--acc:#0b6e8a;--card:#fff;--on:#fff}
@media(prefers-color-scheme:dark){:root{--bg:#10171d;--ink:#e6edf2;--mute:#8d9ba7;--line:#26323c;--acc:#5cc3de;--card:#17212a;--on:#08222b}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.4 system-ui,sans-serif}
header{padding:16px 14px 6px;max-width:760px;margin:auto}
h1{font:700 1.5rem/1.1 Georgia,serif;margin:0}header p{color:var(--mute);margin:4px 0 0;font-size:.85rem}
.bar{position:sticky;top:0;z-index:5;background:var(--bg);border-bottom:1px solid var(--line);padding:8px 0}
.bar>div{max-width:760px;margin:auto;padding:0 14px}
#q{width:100%;padding:11px 12px;border:1px solid var(--line);border-radius:10px;background:var(--card);color:var(--ink);font:inherit;margin-bottom:8px}
#chips{display:flex;gap:8px;overflow-x:auto;padding-bottom:4px;scrollbar-width:none}
#chips::-webkit-scrollbar{display:none}
.chip{flex:none;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:9px 15px;font:inherit;font-size:.92rem;cursor:pointer}
.chip[aria-pressed=true]{background:var(--acc);border-color:var(--acc);color:var(--on);font-weight:600}
main{max-width:760px;margin:auto;padding:4px 14px 60px}
.item{display:block;padding:14px 2px;border-bottom:1px solid var(--line);color:var(--ink);text-decoration:none}
.item b{font-weight:600}.item:active,.item:focus-visible{background:var(--card)}
.item small{display:block;color:var(--mute);margin-top:4px;font-size:.82rem}
#more{display:block;margin:18px auto;padding:12px 22px}
.empty{color:var(--mute);padding:30px 0;text-align:center}
</style></head><body>
<header><h1>My Newsroom</h1><p>Updated {{NOW}}. Refreshes every 10 minutes.</p></header>
<div class="bar"><div><input id="q" type="search" placeholder="Search headlines" aria-label="Search headlines"><div id="chips"></div></div></div>
<main><div id="list"></div><button id="more" class="chip" hidden>Show more</button></main>
<script id="d" type="application/json">{{DATA}}</script>
<script>
var D=JSON.parse(document.getElementById("d").textContent),cat=decodeURIComponent(location.hash.slice(1))||"All",shown=40;
if(D.cats.indexOf(cat)<0)cat="All";
function ago(ts){if(!ts)return"";var m=(Date.now()/1000-ts)/60;return m<60?Math.max(1,Math.round(m))+" min ago":m<1440?Math.round(m/60)+" h ago":Math.round(m/1440)+" d ago"}
function render(){var q=document.getElementById("q").value.toLowerCase(),seen={},rows=D.items.filter(function(i){
if(cat!="All"&&i.c!=cat)return false;if(q&&(i.t+i.s).toLowerCase().indexOf(q)<0)return false;
if(seen[i.l])return false;seen[i.l]=1;return true}).sort(function(a,b){return b.d-a.d});
var list=document.getElementById("list");list.textContent="";
rows.slice(0,shown).forEach(function(i){var a=document.createElement("a");a.className="item";a.href=i.l;a.target="_blank";a.rel="noopener";
var b=document.createElement("b");b.textContent=i.t;var s=document.createElement("small");s.textContent=i.s+(cat=="All"?" · "+i.c:"")+" · "+ago(i.d);
a.appendChild(b);a.appendChild(s);list.appendChild(a)});
if(!rows.length){var e=document.createElement("div");e.className="empty";e.textContent="No headlines found.";list.appendChild(e)}
document.getElementById("more").hidden=rows.length<=shown}
function chips(){var c=document.getElementById("chips");c.textContent="";["All"].concat(D.cats).forEach(function(n){
var b=document.createElement("button");b.className="chip";b.textContent=n;b.setAttribute("aria-pressed",n==cat);
b.onclick=function(){cat=n;shown=40;location.hash=encodeURIComponent(n);chips();render();window.scrollTo(0,0)};c.appendChild(b)});
var on=c.querySelector("[aria-pressed=true]");if(on)c.scrollLeft=on.offsetLeft-20}
document.getElementById("q").oninput=function(){shown=40;render()};
document.getElementById("more").onclick=function(){shown+=40;render()};
chips();render();
</script></body></html>"""

if __name__ == "__main__":
    main()
