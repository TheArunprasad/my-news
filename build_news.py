"""Fetches RSS/Atom feeds and writes docs/index.html (RealTechster design). Standard library only."""
import html, json, os, re, urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime

NA, EA, TW, EU, ME, SA, SE, LA = ("North America", "East Asia", "Taiwan", "Europe",
                                  "Middle East", "South Asia", "Southeast Asia", "South America")
DOMAINS = [("AE","Aerospace Engineering"),("AG","Agricultural Engineering"),("AR","Architecture and Planning"),("BM","Biomedical Engineering"),
 ("BT","Biotechnology"),("CE","Civil Engineering"),("CH","Chemical Engineering"),("CS","Computer Science & IT"),("CY","Chemistry"),
 ("DA","Data Science & AI"),("EC","Electronics & Communication"),("EE","Electrical Engineering"),("ES","Environmental Science & Engineering"),
 ("EY","Ecology and Evolution"),("GE","Geomatics Engineering"),("GG","Geology & Geophysics"),("IN","Instrumentation Engineering"),
 ("MA","Mathematics"),("ME","Mechanical Engineering"),("MN","Mining Engineering"),("MT","Metallurgical Engineering"),
 ("NM","Naval Architecture & Marine"),("PE","Petroleum Engineering"),("PH","Physics"),("PI","Production & Industrial"),
 ("RA","Robotics & Automation"),("ST","Statistics"),("XE","Engineering Sciences"),("XH","Humanities & Social Sciences"),("XL","Life Sciences")]
# (source, feed url, home region, domain code, industry-panel flag).
# A code ending in * means: classify each story by keywords, and use that code if nothing matches.
FEEDS = [
 ("TechCrunch","https://techcrunch.com/feed/",NA,"CS*",1),("The Verge","https://www.theverge.com/rss/index.xml",NA,"CS*",1),
 ("Wired","https://www.wired.com/feed/rss",NA,"CS*",1),("Engadget","https://www.engadget.com/rss.xml",NA,"CS*",1),
 ("Techmeme","https://www.techmeme.com/feed.xml",NA,"CS*",1),("ZDNet","https://www.zdnet.com/news/rss.xml",NA,"CS*",1),
 ("SCMP Tech","https://www.scmp.com/rss/36/feed",EA,"CS*",1),("TechNode","https://technode.com/feed/",EA,"CS*",1),
 ("KrASIA","https://kr-asia.com/feed",SE,"CS*",1),("Nikkei Asia","https://asia.nikkei.com/rss/feed/nar",EA,"CS*",1),
 ("DealStreetAsia","https://www.dealstreetasia.com/feed/",SE,"CS*",1),("e27","https://e27.co/feed/",SE,"CS*",1),
 ("Focus Taiwan","https://focustaiwan.tw/rss/aall.xml",TW,"EC*",1),("Rest of World","https://restofworld.org/feed/",LA,"CS*",1),
 ("Inc42","https://inc42.com/feed/",SA,"CS*",1),("YourStory","https://yourstory.com/feed",SA,"CS*",1),
 ("MediaNama","https://www.medianama.com/feed/",SA,"CS*",1),("ET Tech","https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms",SA,"CS*",1),
 ("Analytics India","https://analyticsindiamag.com/feed/",SA,"DA*",1),("Wamda","https://www.wamda.com/feed",ME,"CS*",1),
 ("Calcalist Tech","https://www.calcalistech.com/ctech/rss",ME,"CS*",1),
 ("Hacker News","https://hnrss.org/frontpage",NA,"CS*",0),("Ars Technica","https://feeds.arstechnica.com/arstechnica/index",NA,"CS*",0),
 ("InfoQ","https://feed.infoq.com/",EU,"CS",0),("The Register","https://www.theregister.com/headlines.atom",EU,"CS*",0),
 ("The New Stack","https://thenewstack.io/feed/",NA,"CS",0),("Krebs on Security","https://krebsonsecurity.com/feed/",NA,"CS",0),
 ("BleepingComputer","https://www.bleepingcomputer.com/feed/",NA,"CS",0),("The Hacker News","https://feeds.feedburner.com/TheHackersNews",NA,"CS",0),
 ("Schneier","https://www.schneier.com/feed/atom/",NA,"CS",0),
 ("MIT Technology Review","https://www.technologyreview.com/feed/",NA,"DA*",0),("VentureBeat","https://venturebeat.com/feed/",NA,"DA*",0),
 ("Google AI Blog","https://blog.google/technology/ai/rss/",NA,"DA",0),("arXiv AI","https://rss.arxiv.org/rss/cs.AI",NA,"DA",0),
 ("KDnuggets","https://www.kdnuggets.com/feed",NA,"DA",0),
 ("IEEE Spectrum","https://spectrum.ieee.org/feeds/feed.rss",NA,"EE*",0),("Power Engineering","https://www.power-eng.com/feed/",NA,"EE",0),
 ("Utility Dive","https://www.utilitydive.com/feeds/news/",NA,"EE",0),("Renewable Energy World","https://www.renewableenergyworld.com/feed/",NA,"EE",0),
 ("CleanTechnica","https://cleantechnica.com/feed/",NA,"EE*",0),("Electrek","https://electrek.co/feed/",NA,"ME*",0),
 ("EE Times","https://www.eetimes.com/feed/",NA,"EC",0),("Electronics Weekly","https://www.electronicsweekly.com/feed/",EU,"EC",0),
 ("Semiconductor Engineering","https://semiengineering.com/feed/",NA,"EC",0),("Hackaday","https://hackaday.com/blog/feed/",NA,"EC*",0),
 ("Tom's Hardware","https://www.tomshardware.com/feeds/all",NA,"EC*",0),("Embedded.com","https://www.embedded.com/feed/",NA,"EC",0),
 ("Light Reading","https://www.lightreading.com/rss.xml",NA,"EC*",0),("Fierce Network","https://www.fierce-network.com/rss/xml",NA,"EC*",0),
 ("Control Engineering","https://www.controleng.com/feed/",NA,"IN",0),
 ("The Robot Report","https://www.therobotreport.com/feed/",NA,"RA",0),("Robohub","https://robohub.org/feed/",EU,"RA",0),
 ("Interesting Engineering","https://interestingengineering.com/feed",NA,"XE*",0),("New Atlas","https://newatlas.com/index.rss",NA,"XE*",0),
 ("Phys.org Engineering","https://phys.org/rss-feed/technology-news/engineering/",EU,"XE",0),("The Engineer","https://www.theengineer.co.uk/rss",EU,"ME*",0),
 ("3DPrint.com","https://3dprint.com/feed/",NA,"ME",0),("Engineering.com","https://www.engineering.com/feed/",NA,"ME*",0),
 ("InsideEVs","https://insideevs.com/rss/news/all/",NA,"ME",0),
 ("Supply Chain Dive","https://www.supplychaindive.com/feeds/news/",NA,"PI",0),("IndustryWeek","https://www.industryweek.com/rss.xml",NA,"PI",0),
 ("Construction Dive","https://www.constructiondive.com/feeds/news/",NA,"CE",0),("New Civil Engineer","https://www.newcivilengineer.com/rss/",EU,"CE",0),
 ("ArchDaily","https://www.archdaily.com/feed",LA,"AR",0),("Dezeen","https://www.dezeen.com/feed/",EU,"AR",0),
 ("Archinect","https://archinect.com/feed/1/news",NA,"AR",0),("Planetizen","https://www.planetizen.com/feed",NA,"AR",0),
 ("ScienceDaily Materials","https://www.sciencedaily.com/rss/matter_energy/materials_science.xml",NA,"MT*",0),
 ("Phys.org Nanotech","https://phys.org/rss-feed/nanotech-news/",EU,"XE*",0),("MetalMiner","https://agmetalminer.com/feed/",NA,"MT",0),
 ("Mining.com","https://www.mining.com/feed/",NA,"MN",0),("Mining Technology","https://www.mining-technology.com/feed/",EU,"MN",0),
 ("Chemistry World","https://www.chemistryworld.com/rss-feeds/news",EU,"CH",0),
 ("Phys.org Chemistry","https://phys.org/rss-feed/chemistry-news/",EU,"CY",0),("ScienceDaily Chemistry","https://www.sciencedaily.com/rss/matter_energy/chemistry.xml",NA,"CY",0),
 ("Fierce Biotech","https://www.fiercebiotech.com/rss/xml",NA,"BT",0),("Labiotech","https://www.labiotech.eu/feed/",EU,"BT",0),
 ("GEN","https://www.genengnews.com/feed/",NA,"BT",0),
 ("Medgadget","https://www.medgadget.com/feed",NA,"BM",0),("MassDevice","https://www.massdevice.com/feed/",NA,"BM",0),
 ("Medical Xpress","https://medicalxpress.com/rss-feed/",EU,"BM",0),
 ("SpaceNews","https://spacenews.com/feed/",NA,"AE",0),("NASA","https://www.nasa.gov/rss/dyn/breaking_news.rss",NA,"AE",0),
 ("Space.com","https://www.space.com/feeds/all",NA,"AE",0),("Phys.org Space","https://phys.org/rss-feed/space-news/",EU,"AE",0),
 ("AgFunderNews","https://agfundernews.com/feed",NA,"AG",0),
 ("Canary Media","https://www.canarymedia.com/rss.rss",NA,"ES",0),("Mongabay","https://news.mongabay.com/feed/",SE,"ES",0),
 ("Carbon Brief","https://www.carbonbrief.org/feed/",EU,"ES",0),
 ("Phys.org Ecology","https://phys.org/rss-feed/biology-news/ecology/",EU,"EY",0),("ScienceDaily Ecology","https://www.sciencedaily.com/rss/plants_animals/ecology.xml",NA,"EY",0),
 ("Geospatial World","https://www.geospatialworld.net/feed/",SA,"GE",0),("Directions Magazine","https://www.directionsmag.com/rss",NA,"GE",0),
 ("ScienceDaily Geology","https://www.sciencedaily.com/rss/earth_climate/geology.xml",NA,"GG",0),("Eos","https://eos.org/feed",NA,"GG",0),
 ("Phys.org Earth","https://phys.org/rss-feed/earth-news/",EU,"GG",0),
 ("Quanta Magazine","https://www.quantamagazine.org/feed/",NA,"MA",0),("ScienceDaily Math","https://www.sciencedaily.com/rss/computers_math/mathematics.xml",NA,"MA",0),
 ("gCaptain","https://gcaptain.com/feed/",NA,"NM",0),("Marine Insight","https://www.marineinsight.com/feed/",SA,"NM",0),
 ("Naval Technology","https://www.naval-technology.com/feed/",EU,"NM",0),
 ("Oilprice","https://oilprice.com/rss/main",NA,"PE",0),("Rigzone","https://www.rigzone.com/news/rss/rigzone_latest.aspx",NA,"PE",0),
 ("Physics World","https://physicsworld.com/feed/",EU,"PH",0),("Phys.org Physics","https://phys.org/rss-feed/physics-news/",EU,"PH",0),
 ("ScienceDaily Physics","https://www.sciencedaily.com/rss/matter_energy/physics.xml",NA,"PH",0),
 ("ScienceDaily Statistics","https://www.sciencedaily.com/rss/computers_math/statistics.xml",NA,"ST",0),
 ("Nature","https://www.nature.com/nature.rss",EU,"XE*",0),("Phys.org Tech","https://phys.org/rss-feed/technology-news/",EU,"XE*",0),
 ("ScienceDaily Tech","https://www.sciencedaily.com/rss/top/technology.xml",NA,"XE*",0),
 ("ScienceDaily Society","https://www.sciencedaily.com/rss/science_society.xml",NA,"XH",0),
 ("Phys.org Social Sciences","https://phys.org/rss-feed/science-news/social-sciences/",EU,"XH",0),
 ("Phys.org Biology","https://phys.org/rss-feed/biology-news/",EU,"XL",0),("ScienceDaily Biology","https://www.sciencedaily.com/rss/plants_animals.xml",NA,"XL",0),
]
# Keyword -> domain, checked in this order (first match wins) for feeds marked with *.
DOMAIN_WORDS = [
 ("RA",r"robot|humanoid|cobot|exoskeleton|autonomous"),("GE",r"geospatial|lidar|remote sensing|surveying|gnss|geomatic"),
 ("NM",r"marine|shipbuilding|submarine|naval|maritime|offshore|vessel"),("MN",r"mining|miner\b|quarry"),
 ("MT",r"metallurg|steel|alloy|aluminium|aluminum|titanium|smelt"),("PE",r"petroleum|crude|drilling|lng\b|opec|shale"),
 ("AE",r"aerospace|aeronautical|avionics|aircraft|aviation|rocket|satellite|spacecraft|spacex|hypersonic|jet engine"),
 ("AG",r"agricultur|farming|crop|irrigation|agritech"),("AR",r"architect|urban planning|skyscraper"),
 ("BM",r"biomedical|medical device|implant|prosthe|surgical|brain-computer"),("BT",r"biotech|genomic|crispr|gene editing|vaccine|mrna"),
 ("GG",r"geologist|geolog|seismic|earthquake|volcan|tectonic"),("CE",r"civil|structural|geotechnical|bridge|tunnel|highway|infrastructure|construction|concrete|railway"),
 ("DA",r"artificial intelligence|ai\b|machine learning|llm|neural network|deep learning|chatgpt|openai|generative"),
 ("EC",r"electronics?|embedded|firmware|pcb|analog|rf engineer|semiconductor|chip|transistor|wafer|lithography|5g|6g|wireless|antenna|fpga|microcontroller|vlsi|tsmc|photonic"),
 ("EE",r"electrical|power plant|power systems?|power grid|grid|transformer|substation|battery|solar|wind turbine|energy storage|inverter|nuclear|electricity"),
 ("CH",r"chemical|process engineer|chemical engineering|refinery|catalyst|polymer|petrochemical|electrolyzer|hydrogen"),("CY",r"chemistry|molecule|chemist"),
 ("PH",r"physics|quantum|particle|photon|laser|superconduct|fusion|plasma"),("MA",r"mathematic|theorem|algebra|conjecture"),
 ("ME",r"mechanical|hvac|automotive|design engineer|turbine|manufactur|3d print|additive|hydraulic|machining|electric vehicle|ev\b"),
 ("PI",r"supply chain|factory|industrial|production line|logistics"),("IN",r"instrumentation|control engineer|plc\b|metrology|scada|calibration"),
 ("ES",r"climate|emission|pollution|carbon|environmental|wildfire|recycl|biodiversity"),("EY",r"ecology|ecosystem|species|wildlife|conservation"),
 ("ST",r"statistic|probability|bayesian"),("XL",r"biology|protein|genetic|neuroscience|microbio"),
 ("CS",r"software|programming|open source|developer|cloud|database|compiler|linux|app\b|startup"),
]
PER_FEED = 10
ATOM = "{http://www.w3.org/2005/Atom}"
# First match wins; otherwise the source's home region is used.
REGION_WORDS = [
    (TW, r"taiwan|tsmc|hsinchu|taipei|mediatek|foxconn"),
    (EA, r"china|chinese|beijing|shenzhen|shanghai|huawei|byd|xiaomi|tencent|alibaba|tokyo|japan|japanese|korea|korean|seoul|samsung|hong kong"),
    (SA, r"india|indian|bengaluru|bangalore|hyderabad|chennai|pune|mumbai|delhi|isro|tata|pakistan|bangladesh"),
    (SE, r"singapore|vietnam|indonesia|malaysia|thailand|philippines"),
    (ME, r"israel|israeli|tel aviv|saudi|riyadh|uae|dubai|abu dhabi|qatar|iran"),
    (EU, r"europe|european|germany|german|munich|france|french|britain|british|london|netherlands|dutch|asml|eindhoven|delft|switzerland|sweden|finland|nokia|ericsson|imec|italy|spain"),
    (LA, r"brazil|brazilian|sao paulo|são paulo|argentina|chile|colombia|latin america"),
    (NA, r"silicon valley|california|texas|boston|seattle|canada|nasa|nvidia|intel|apple|google|microsoft|openai|tesla|u\.s\.|american"),
]

def domain_of(text, default):
    low = text.lower()
    for code, pat in DOMAIN_WORDS:
        if re.search(r"\b(?:" + pat + r")", low):
            return code
    return default

def region_of(text, default):
    low = text.lower()
    for name, pat in REGION_WORDS:
        if re.search(r"\b(?:" + pat + r")\b", low):
            return name
    return default

def clean(s, n=190):
    s = html.unescape(re.sub(r"<[^>]+>", " ", s or ""))
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) <= n else s[:n].rsplit(" ", 1)[0] + "…"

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
    name, url, home, domain, ind = job
    out = []
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 personal-news-reader"})
        root = ET.fromstring(urllib.request.urlopen(req, timeout=20).read())
        for e in (root.iter("item") if root.tag != ATOM + "feed" else root.iter(ATOM + "entry")):
            title = html.unescape((e.findtext("title") or e.findtext(ATOM + "title") or "").strip())
            link = (e.findtext("link") or "").strip()
            if not link:
                l = e.find(ATOM + "link")
                link = l.get("href", "") if l is not None else ""
            ts = parse_date(e.findtext("pubDate") or e.findtext(ATOM + "updated") or e.findtext(ATOM + "published") or "")
            summ = clean(e.findtext("description") or e.findtext(ATOM + "summary") or e.findtext(ATOM + "content") or "")
            if title and link.startswith(("http://", "https://")):
                out.append({"c": domain_of(title + " " + summ, domain[:-1]) if domain.endswith("*") else domain, "n": ind, "s": name, "t": title, "l": link, "d": ts, "x": summ,
                            "r": region_of(title + " " + summ, home)})
    except Exception as ex:
        print(f"skip {name}: {ex}")
    out.sort(key=lambda x: x["d"], reverse=True)
    return out[:PER_FEED]

def jget(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 personal-news-reader", "Accept": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=25).read())

SOFT = re.compile(r"software|developer|programmer|devops|front-?end|back-?end|full.?stack|cloud|platform|\bsre\b|site reliability|solutions? architect|security engineer|\bqa\b|\bweb\b|mobile|\bios\b|android|java\b|python|\.net|react|node\.?js|data engineer|data scientist|machine learning|\bml\b|\bai\b|llm|analytics|database|sysadmin|it support")

def job_domain(title, extra="", loose=False):
    low = title.lower()
    if SOFT.search(low):
        return "DA" if re.search(r"data|machine learning|\bml\b|\bai\b|llm|analytics", low) else "CS"
    c = domain_of(title, None)
    if c:
        return c
    if re.search(r"engineer|technician|researcher|scientist|trainee|apprentice", low):
        return "XE"
    if loose:
        c = domain_of(title + " " + extra, None)
        if c:
            return c
        if re.search(r"engineer|b\.?e\b|b\.?tech|diploma|\bgate\b", (title + " " + extra).lower()):
            return "XE"
    return None

def job_type(title):
    low = title.lower()
    if re.search(r"\bintern(ship)?s?\b|\btrainee\b", low): return "Internship"
    if re.search(r"part.?time", low): return "Part-time"
    if re.search(r"contract|freelance", low): return "Contract"
    return "Full-time"

def mk(title, co, loc, url, ts, rem, extra, src, ty=None, loose=False):
    title = html.unescape(title or "").strip()
    code = job_domain(title, extra, loose)
    if not (title and code and (url or "").startswith("http")):
        return None
    return {"t": title, "co": html.unescape(co or "").strip(), "loc": loc or "", "l": url, "d": ts,
            "c": code, "rem": bool(rem), "ty": ty or job_type(title), "s": src}

TYPES = {"full_time": "Full-time", "part_time": "Part-time", "contract": "Contract", "internship": "Internship", "freelance": "Contract"}

def jobs_remotive():
    return [mk(j["title"], j.get("company_name"), j.get("candidate_required_location"), j["url"], parse_date(j.get("publication_date", "")),
               True, j.get("category", "") + " " + " ".join(j.get("tags", [])), "Remotive", TYPES.get(j.get("job_type")))
            for j in jget("https://remotive.com/api/remote-jobs?limit=150")["jobs"]]

def jobs_remoteok():
    return [mk(j.get("position", ""), j.get("company"), j.get("location") or "Remote", j.get("url", ""), parse_date(j.get("date", "")),
               True, " ".join(j.get("tags", [])), "RemoteOK") for j in jget("https://remoteok.com/api")[1:] if isinstance(j, dict)]

def jobs_arbeitnow():
    return [mk(j["title"], j.get("company_name"), j.get("location"), j["url"], int(j.get("created_at") or 0),
               j.get("remote"), " ".join(j.get("tags", [])), "Arbeitnow") for j in jget("https://www.arbeitnow.com/api/job-board-api")["data"]]

def jobs_jobicy():
    out = []
    for j in jget("https://jobicy.com/api/v2/remote-jobs?count=50")["jobs"]:
        jt = j.get("jobType")
        jt = (jt[0] if isinstance(jt, list) and jt else jt or "").lower().replace("-", "_").replace(" ", "_")
        out.append(mk(j["jobTitle"], j.get("companyName"), j.get("jobGeo"), j["url"], parse_date(j.get("pubDate", "")),
                      True, " ".join(j.get("jobIndustry", [])) if isinstance(j.get("jobIndustry"), list) else "", "Jobicy", TYPES.get(jt)))
    return out

def jobs_freejobalert():
    req = urllib.request.Request("https://www.freejobalert.com/feed/", headers={"User-Agent": "Mozilla/5.0 personal-news-reader"})
    root = ET.fromstring(urllib.request.urlopen(req, timeout=25).read())
    out = []
    for e in root.iter("item"):
        extra = clean(e.findtext("description") or "", 600) + " " + " ".join((c.text or "") for c in e.findall("category"))
        out.append(mk(e.findtext("title") or "", "", "India", (e.findtext("link") or "").strip(), parse_date(e.findtext("pubDate") or ""),
                      False, extra, "FreeJobAlert", "Government", True))
    return out

def jobs_muse():
    out = []
    for cat in ("Engineering", "Science+and+Engineering"):
        for pg in range(3):
            try:
                data = jget(f"https://www.themuse.com/api/public/jobs?category={cat}&page={pg}&descending=true")
            except Exception:
                break
            for j in data.get("results", []):
                locs = [l.get("name", "") for l in j.get("locations", [])]
                lv = [(l.get("short_name") or l.get("name") or "").lower() for l in j.get("levels", [])]
                out.append(mk(j["name"], (j.get("company") or {}).get("name"), ", ".join(locs[:2]), (j.get("refs") or {}).get("landing_page", ""),
                              parse_date(j.get("publication_date", "")), any("emote" in l or "lexible" in l for l in locs), "", "The Muse",
                              "Internship" if any("intern" in l for l in lv) else None))
    return out

def collect_jobs():
    out, seen = [], set()
    for fn in (jobs_muse, jobs_freejobalert, jobs_remotive, jobs_remoteok, jobs_arbeitnow, jobs_jobicy):
        try:
            rows = [j for j in fn() if j][:150]
            print(f"jobs {fn.__name__}: {len(rows)}")
            out += [j for j in rows if not (j["l"] in seen or seen.add(j["l"]))]
        except Exception as ex:
            print(f"skip {fn.__name__}: {ex}")
    out.sort(key=lambda j: j["d"], reverse=True)
    return out[:400]

def main():
    with ThreadPoolExecutor(12) as ex:
        items = [i for r in ex.map(fetch, FEEDS) for i in r]
    now = datetime.now(timezone.utc)
    data = {"domains": DOMAINS, "items": items, "built": int(now.timestamp()),
            "sources": len({i["s"] for i in items}), "every": 10, "jobs": collect_jobs()}
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    page = PAGE.replace("{{DATA}}", blob)
    os.makedirs("docs", exist_ok=True)
    open("docs/index.html", "w", encoding="utf-8").write(page)
    print(f"wrote {len(items)} items from {data['sources']} sources")

PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>RealTechster</title><link rel="icon" href="data:image/svg+xml,%3Csvg xmlns=%27http://www.w3.org/2000/svg%27 viewBox=%270 0 28 28%27 fill=%27none%27%3E%3Crect width=%2728%27 height=%2728%27 rx=%276%27 fill=%27%23101418%27/%3E%3Cpath d=%27M14 3 23.5 8.5v11L14 25 4.5 19.5v-11L14 3Z%27 stroke=%27%2393ccff%27 stroke-width=%271.8%27 stroke-linejoin=%27round%27/%3E%3Cpath d=%27M8 14.5h2.8l2.1-5 3 9.5 2.1-4.5H20%27 stroke=%27%232fd4b5%27 stroke-width=%271.9%27 stroke-linecap=%27round%27 stroke-linejoin=%27round%27/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Commissioner:wght@400;500&family=Red+Hat+Display:wght@400;600;700&family=Source+Code+Pro:wght@500&display=swap" rel="stylesheet">
<style>
:root{--bg:#101418;--deep:#0b0e13;--s1:#191c21;--s2:#1d2025;--line:#3f4851;--ink:#e1e2e9;--mute:#bec7d3;--acc:#93ccff;--blue:#0099e6;--on:#003351;--sel:#284c69;--soft:#99bcde}
*{box-sizing:border-box}html{scroll-behavior:smooth;scroll-padding-top:76px}
body{margin:0;background:var(--bg);color:var(--ink);font:400 15px/1.5 Commissioner,system-ui,sans-serif}
a{color:inherit;text-decoration:none}button{font:inherit;color:inherit;cursor:pointer}
:focus-visible{outline:2px solid var(--acc);outline-offset:2px}
.wrap{max-width:1280px;margin:auto;padding:0 24px}
.hd{background:var(--bg);border-bottom:1px solid var(--line);position:sticky;top:0;z-index:20}
.hd .wrap{height:64px;display:flex;align-items:center;justify-content:space-between;gap:16px}
.l{display:flex;align-items:center;gap:24px;min-width:0}
.brand .tx{color:var(--acc)}
.brand{display:flex;align-items:center;gap:10px;font:600 18px 'Red Hat Display',sans-serif;letter-spacing:-.025em;flex:none}
nav{display:flex;gap:4px;overflow-x:auto;scrollbar-width:none}nav::-webkit-scrollbar{display:none}
nav a{padding:6px 12px;border-radius:6px;font-size:14px;color:var(--mute);white-space:nowrap}
nav a:hover{color:var(--ink)}nav a[aria-current=true]{background:var(--s1);color:var(--acc)}
.r{display:flex;align-items:center;gap:10px;flex:none}
.sb{display:flex;align-items:center;gap:8px;background:var(--s1);border:1px solid var(--line);border-radius:8px;padding:0 10px;height:36px;width:260px}
.sb input{flex:1;min-width:0;background:none;border:0;color:var(--ink);font:inherit;font-size:13px;outline:0}
.sb:focus-within{border-color:var(--acc)}
.btn{display:inline-flex;align-items:center;gap:7px;height:36px;padding:0 13px;border-radius:8px;border:1px solid var(--line);background:var(--s1);font-size:13px}
.btn:hover{border-color:var(--acc)}.btn.p{background:var(--acc);border-color:var(--acc);color:var(--on);font-weight:500}
.btn.on{color:var(--acc);border-color:var(--acc)}
.badge{font:500 11px 'Source Code Pro',monospace;background:var(--sel);color:var(--acc);border-radius:4px;padding:1px 6px}
.st{background:var(--deep);border-bottom:1px solid var(--line);font:500 11px 'Source Code Pro',monospace;color:var(--mute)}
.st .wrap{display:flex;align-items:center;gap:14px;min-height:36px;flex-wrap:wrap;padding-top:6px;padding-bottom:6px}
.dot{width:7px;height:7px;border-radius:50%;background:var(--blue);display:inline-block;margin-right:8px}
.st .sep{color:var(--line)}.st .sync{margin-left:auto;background:none;border:0;color:var(--acc);font:inherit;display:flex;gap:6px;align-items:center}
main{padding:32px 0 8px}
.top{display:grid;grid-template-columns:repeat(12,1fr);gap:24px}
.disp{grid-column:1/-1;background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:18px 20px}
.dh{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}
.dh b{font:600 15px 'Red Hat Display',sans-serif;font-weight:600}
.mono{font:500 11px 'Source Code Pro',monospace}.acc{color:var(--acc)}.mute{color:var(--mute)}
.dpg{display:grid;grid-template-columns:repeat(3,1fr);gap:24px}.dp{display:block;padding:10px 0 4px}
.dp h4{margin:6px 0 4px;font:600 15px/1.3 'Red Hat Display',sans-serif}
.dp .row{display:flex;justify-content:space-between}
.tg{text-transform:uppercase;letter-spacing:.04em;color:var(--acc)}
.hero{margin-top:22px}.hero>*,.disp .dp{animation:fadein .6s ease both}@keyframes fadein{from{opacity:0;transform:translateY(8px)}}@media(prefers-reduced-motion:reduce){.hero>*,.disp .dp{animation:none}}
.pills{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px}
.pill{font:500 11px 'Source Code Pro',monospace;border:1px solid var(--line);border-radius:4px;padding:2px 8px;background:var(--s1)}
.pill.t{background:var(--sel);border-color:var(--acc);color:var(--acc);text-transform:uppercase}
h1.hl{font:700 clamp(28px,4.2vw,44px)/1.1 'Red Hat Display',sans-serif;letter-spacing:-.02em;margin:0 0 14px;max-width:900px}
.sum{color:var(--mute);font-size:16px;max-width:820px;margin:0 0 18px}
.meta{display:flex;align-items:center;gap:14px;flex-wrap:wrap;border-top:1px solid var(--line);padding-top:14px}
.meta .grow{flex:1}
h2.sec{font:700 28px 'Red Hat Display',sans-serif;letter-spacing:-.015em;margin:0 0 4px}
.sub{color:var(--mute);margin:0 0 18px}
section.blk{margin-top:56px}
.fh{display:flex;justify-content:space-between;align-items:flex-end;gap:16px;flex-wrap:wrap;margin-bottom:6px}
.rng{display:flex;gap:6px;flex-wrap:wrap}
.ch{font-size:13px;border:1px solid var(--line);border-radius:999px;background:var(--s1);padding:5px 14px}
.ch[aria-pressed=true]{background:var(--sel);border-color:var(--acc);color:var(--acc)}
.fl{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:0 0 14px;font-size:13px;color:var(--mute)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:20px}
.card{background:var(--s1);border:1px solid var(--line);border-radius:10px;display:flex;flex-direction:column;overflow:hidden}
.card:hover{border-color:var(--soft)}
.cb{padding:16px 18px;display:flex;flex-direction:column;gap:8px;flex:1}
.cb .row{display:flex;justify-content:space-between;gap:8px}
.cb h3{margin:0;font:600 18px/1.3 'Red Hat Display',sans-serif}
.cb p{margin:0;color:var(--mute);font-size:14px;display:-webkit-box;-webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.cf{display:flex;justify-content:space-between;align-items:center;border-top:1px solid var(--line);padding:10px 18px;font-size:13px}
.sv{background:none;border:0;display:flex;gap:6px;align-items:center;color:var(--mute);font-size:13px;padding:2px}
.sv[aria-pressed=true]{color:var(--acc)}
#more{display:block;margin:22px auto 0}
.empty{grid-column:1/-1;text-align:center;color:var(--mute);padding:40px 0}
.trend{background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:18px 20px}
.trend .th{display:flex;justify-content:space-between;align-items:center;margin-bottom:14px;font:600 18px 'Red Hat Display',sans-serif}
.tg4{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.tcard{display:block;background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:14px}
.tcard:hover{border-color:var(--soft)}.tcard b{display:block;font:600 16px 'Red Hat Display',sans-serif;margin:6px 0 4px}
.tcard span.d{color:var(--mute);font-size:13px;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden}
.rg{display:grid;grid-template-columns:repeat(4,1fr);gap:14px}
.rc{text-align:left;background:var(--s1);border:1px solid var(--line);border-radius:8px;padding:16px}
.rc:hover,.rc[aria-pressed=true]{border-color:var(--acc)}
.rc .top2{display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px}
.rc b{font:600 17px 'Red Hat Display',sans-serif}.rc p{margin:0;color:var(--mute);font-size:13px}
.dm{display:flex;flex-wrap:wrap;gap:10px}
.dm .ch{border-radius:6px;padding:8px 14px;font-size:14px}
.two{display:grid;grid-template-columns:1fr 1fr;gap:20px}
.pn{background:var(--s1);border:1px solid var(--line);border-radius:10px;padding:20px 22px}
.pn .ph{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px;font:600 18px 'Red Hat Display',sans-serif}
.li{display:block;padding:14px 0;border-top:1px solid var(--line)}.li:first-of-type{border-top:0}
.li h4{margin:6px 0 4px;font:600 16px/1.3 'Red Hat Display',sans-serif}
footer{margin-top:64px;border-top:1px solid var(--line);padding:26px 0 40px}
footer .wrap{display:flex;justify-content:space-between;gap:20px;flex-wrap:wrap;align-items:flex-start}
footer b{font:600 17px 'Red Hat Display',sans-serif}footer p{margin:4px 0 0;color:var(--mute);font-size:13px}
footer nav a{font-size:13px}
[hidden]{display:none!important}
.jc{display:flex;gap:12px;flex-wrap:wrap;align-items:center;margin-bottom:12px}
.sel{height:36px;border-radius:8px;border:1px solid rgba(255,255,255,.16);background:rgba(255,255,255,.07);color:var(--ink);font:inherit;font-size:14px;padding:0 10px;max-width:100%}
.sel option{background:#191c21;color:#e1e2e9}
.lk{font-size:13px;border:1px solid rgba(255,255,255,.16);border-radius:999px;padding:5px 14px;background:rgba(255,255,255,.07)}.lk:hover{border-color:var(--acc);color:var(--acc)}
.jb{display:flex;gap:6px;flex-wrap:wrap}.job h3{font-size:17px}.job .co{color:var(--mute);font-size:14px;margin:0}
footer .jn{width:100%;margin:10px 0 0;color:var(--mute);font-size:12px}
/* liquid glass */
body::before{content:"";position:fixed;inset:0;z-index:-1;pointer-events:none;background:radial-gradient(38% 34% at 12% 8%,rgba(0,153,230,.38),transparent 70%),radial-gradient(34% 30% at 88% 22%,rgba(140,90,255,.30),transparent 70%),radial-gradient(40% 34% at 55% 62%,rgba(0,200,170,.16),transparent 70%),radial-gradient(40% 34% at 15% 92%,rgba(255,120,160,.16),transparent 70%)}
.card,.disp,.trend,.pn,.rc,.tcard{background:linear-gradient(135deg,rgba(255,255,255,.11),rgba(255,255,255,.03) 45%,rgba(255,255,255,.07));-webkit-backdrop-filter:blur(18px) saturate(170%);backdrop-filter:blur(18px) saturate(170%);border:1px solid rgba(255,255,255,.16);box-shadow:inset 0 1px 0 rgba(255,255,255,.28),inset 0 -1px 0 rgba(255,255,255,.04),0 8px 28px rgba(0,0,0,.28)}
.tcard{background:linear-gradient(135deg,rgba(255,255,255,.08),rgba(255,255,255,.02))}
.card{position:relative;transition:transform .25s ease,border-color .25s ease,box-shadow .25s ease}
.card::after{content:"";position:absolute;inset:0;border-radius:inherit;pointer-events:none;background:radial-gradient(120% 60% at 0% 0%,rgba(255,255,255,.14),transparent 55%)}
.card:hover{transform:translateY(-3px);border-color:rgba(147,204,255,.55);box-shadow:inset 0 1px 0 rgba(255,255,255,.4),0 14px 36px rgba(0,0,0,.38)}
.card .cf{border-top-color:rgba(255,255,255,.12);position:relative;z-index:1}.cb{position:relative;z-index:1}
.hd{background:rgba(16,20,24,.62);-webkit-backdrop-filter:blur(16px) saturate(160%);backdrop-filter:blur(16px) saturate(160%);border-bottom-color:rgba(255,255,255,.12)}
.st{background:rgba(11,14,19,.55);border-bottom-color:rgba(255,255,255,.1)}
.ch,.btn,.sb,.pill{-webkit-backdrop-filter:blur(10px);backdrop-filter:blur(10px)}
.ch,.sb,.btn:not(.p),.pill{background:rgba(255,255,255,.07);border-color:rgba(255,255,255,.16)}
.ch[aria-pressed=true],.pill.t{background:rgba(147,204,255,.20);border-color:rgba(147,204,255,.6)}
.dp,.li{border-top-color:rgba(255,255,255,.12)}.dp:first-of-type,.li:first-of-type{border-top-color:transparent}
@supports not ((backdrop-filter:blur(1px)) or (-webkit-backdrop-filter:blur(1px))){.card,.disp,.trend,.pn,.rc,.tcard{background:#1d2025}}
@media(prefers-reduced-motion:reduce){.card{transition:none}.card:hover{transform:none}}
@media(max-width:1000px){.dpg{grid-template-columns:1fr;gap:0}.dp{border-top:1px solid var(--line)}.grid{grid-template-columns:repeat(2,1fr)}.tg4,.rg{grid-template-columns:repeat(2,1fr)}.sb{width:190px}}
@media(max-width:700px){.wrap{padding:0 16px}.hd .wrap{height:auto;flex-wrap:wrap;padding-top:10px;padding-bottom:10px}.l{width:100%;flex-direction:column;align-items:flex-start;gap:6px}
nav{width:100%}.r{width:100%}.sb{flex:1;width:auto}.grid,.two{grid-template-columns:1fr}.tg4,.rg{grid-template-columns:1fr}html{scroll-padding-top:150px}
.st .sync{margin-left:0}}
@media(prefers-reduced-motion:reduce){html{scroll-behavior:auto}}
</style></head><body id="top">
<header class="hd"><div class="wrap">
 <div class="l"><a class="brand" href="#top" aria-label="RealTechster home"><svg width="30" height="30" viewBox="0 0 28 28" fill="none" aria-hidden="true"><defs><linearGradient id="lg" x1="3" y1="2" x2="25" y2="26" gradientUnits="userSpaceOnUse"><stop stop-color="#93ccff"/><stop offset="1" stop-color="#2fd4b5"/></linearGradient></defs><path d="M14 2.2 24.2 8v12L14 25.8 3.8 20V8L14 2.2Z" fill="rgba(147,204,255,.10)" stroke="url(#lg)" stroke-width="1.8" stroke-linejoin="round"/><path d="M7.6 14.6h3l2.1-5.2 3.1 9.6 2.2-4.4h2.4" stroke="url(#lg)" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/></svg><span>Real<span class="tx">Techster</span></span></a>
 <nav id="nav"><a href="#top" aria-current="true">Home</a><a href="#latest">Latest</a><a href="#regions">Regions</a><a href="#domains">Engineering</a><a href="#jobs">Jobs</a><a href="#industry">Industries</a><a href="#research">Research</a></nav></div>
 <div class="r"><label class="sb"><svg width="16" height="16" viewBox="0 0 16 16" fill="none" aria-hidden="true"><circle cx="7" cy="7" r="5" stroke="#bec7d3" stroke-width="1.5"/><path d="m11 11 3.5 3.5" stroke="#bec7d3" stroke-width="1.5" stroke-linecap="round"/></svg><input id="q" type="search" placeholder="Search Taiwan chips, Boston AI..." aria-label="Search headlines"></label>
 <button class="btn" id="savedBtn" aria-pressed="false">Saved <span class="badge" id="savedN">0</span></button></div>
</div></header>
<div class="st"><div class="wrap"><span><i class="dot"></i>Automated Feed Active</span><span class="sep">|</span><span id="last"></span><span class="sep">|</span><span id="next"></span>
 <button class="sync" id="sync" type="button">Sync now</button></div></div>
<main class="wrap">
 <div class="top"><aside class="disp"><div class="dh"><b>Dispatches</b><span class="mono acc">3 briefings</span></div><div class="dpg" id="disp"></div></aside></div>
 <article class="hero" id="hero"></article>
 <section class="blk" id="latest">
  <div class="fh"><div><h2 class="sec">Latest Global News</h2><p class="sub">Continuously aggregated and classified from verified international publications.</p></div>
  <div class="rng" id="rng"></div></div>
  <div class="fl" id="fl"></div><div class="grid" id="grid"></div><button class="btn" id="more" hidden>Show more</button>
 </section>
 <section class="blk"><div class="trend"><div class="th"><span>Trending Now</span><span class="mono mute">Highest cross-publisher velocity</span></div><div class="tg4" id="trend"></div></div></section>
 <section class="blk" id="regions"><h2 class="sec">Global Technology Regions</h2><p class="sub">Track engineering hubs, research institutions, and industrial ecosystems worldwide.</p><div class="rg" id="rg"></div></section>
 <section class="blk" id="domains"><h2 class="sec" style="margin-bottom:18px">Engineering Domains</h2><div class="dm" id="dm"></div></section>
 <section class="blk" id="jobs"><h2 class="sec">Jobs by Engineering Domain</h2><p class="sub">Live openings sorted into the same 30 domains, plus one-tap searches on the big job sites.</p>
  <div class="jc"><select class="sel" id="jdom" aria-label="Domain"></select><div class="rng" id="jtype"></div></div>
  <div class="fl" id="jsearch"></div><div class="grid" id="jgrid"></div><button class="btn" id="jmore" hidden>Show more jobs</button></section>
 <section class="blk two"><div class="pn" id="research"><div class="ph"><span>Research &amp; Scientific Discoveries</span></div><div id="resL"></div></div>
 <div class="pn" id="industry"><div class="ph"><span>Industry &amp; Startup News</span></div><div id="indL"></div></div></section>
</main>
<footer><div class="wrap"><div><b>RealTechster</b><p>Understand the Technology Shaping Tomorrow. · Global Regions × Engineering Domains × Industries</p></div>
<nav><a href="#top">Back to top</a><a href="#latest">Latest</a><a href="#regions">Regions</a><a href="#domains">Domains</a><a href="#jobs">Jobs</a></nav></div><p class="jn">Live job listings via The Muse, FreeJobAlert, Remotive, RemoteOK, Arbeitnow and Jobicy. Always check the employer’s own page before applying.</p></footer>
<script id="d" type="application/json">{{DATA}}</script>
<script>
var D=JSON.parse(document.getElementById("d").textContent),NOW=Date.now()/1000;
var REG={"North America":"Silicon Valley, Boston, Seattle, Austin · AI, silicon, cloud, aerospace.","East Asia":"Shenzhen, Beijing, Shanghai, Tokyo, Seoul · Electronics, robotics, batteries, 6G.","Taiwan":"Taipei, Hsinchu · Semiconductor design, chip fabrication, advanced packaging.","Europe":"London, Cambridge, Munich, Eindhoven · Industrial engineering, lithography, EV.","Middle East":"Tel Aviv, Riyadh · Cybersecurity, AI infrastructure, defence, smart cities.","South Asia":"Bengaluru, Hyderabad, Chennai, Pune · IC design, aerospace, EV, telecom.","Southeast Asia":"Singapore · Semiconductor ecosystem, biotech, advanced manufacturing.","South America":"São Paulo · Agritech, industrial automation, energy technology, fintech."};
var RANGES=[["latest","Latest",0],["today","Today",86400],["week","This week",604800],["month","This month",2592000]];
var S={q:"",region:"",domain:"",range:"latest",saved:false,shown:12},saved={};
try{JSON.parse(localStorage.getItem("rt_saved")||"[]").forEach(function(i){saved[i.l]=i})}catch(e){}
var seen={},all=D.items.filter(function(i){if(seen[i.l])return false;seen[i.l]=1;return true}).sort(function(a,b){return b.d-a.d});
function $(id){return document.getElementById(id)}
function h(tag,cls,txt){var e=document.createElement(tag);if(cls)e.className=cls;if(txt!=null)e.textContent=txt;return e}
function ago(ts){if(!ts)return"";var m=Math.max(1,Math.round((NOW-ts)/60));return m<60?m+"m ago":m<1440?Math.floor(m/60)+"h "+("0"+m%60).slice(-2)+"m ago":Math.floor(m/1440)+"d ago"}
var MO=["Jan","Feb","Mar","Apr","May","Jun","Jul","Aug","Sep","Oct","Nov","Dec"];
function hm(t){var d=new Date(t*1000);return ("0"+d.getUTCHours()).slice(-2)+":"+("0"+d.getUTCMinutes()).slice(-2)}
function dmy(t){var d=new Date(t*1000);return MO[d.getUTCMonth()]+" "+d.getUTCDate()+", "+d.getUTCFullYear()}
var DN={};D.domains.forEach(function(d){DN[d[0]]=d[1]});
function tag(i){return i.r+" · "+DN[i.c]}
function persist(){try{localStorage.setItem("rt_saved",JSON.stringify(Object.keys(saved).map(function(k){return saved[k]})))}catch(e){}$("savedN").textContent=Object.keys(saved).length}
function saveBtn(i,label){var b=h("button","sv");b.type="button";var go=function(){var on=!!saved[i.l];b.setAttribute("aria-pressed",on);b.textContent=(on?"Saved":label||"Save")};
 b.onclick=function(){if(saved[i.l])delete saved[i.l];else saved[i.l]=i;persist();go();if(S.saved)renderFeed()};go();return b}
var hero=null,disp=[],used={},pool=[],bySrc={};
all.forEach(function(i){if(i.x&&i.x.length>60&&pool.length<12&&(bySrc[i.s]=(bySrc[i.s]||0)+1)<=2)pool.push(i)});
var ROT=300000,slot=Math.floor(Date.now()/ROT);
function pick(){hero=pool.length?pool[slot%pool.length]:(all[0]||null);used={};disp=[];
 if(hero){used[hero.l]=1;var ss={};ss[hero.s]=1;all.forEach(function(i){if(disp.length<3&&!ss[i.s]&&!used[i.l]){ss[i.s]=1;disp.push(i);used[i.l]=1}})}}
pick();
function rotLabel(){var r=$("rot");if(r){var m=Math.ceil((ROT-(Date.now()%ROT))/60000);r.textContent="Next top story in "+m+" min"}}
function renderHero(){var H=$("hero"),d=$("disp");H.textContent="";d.textContent="";
 if(!hero){H.appendChild(h("p","sub","No headlines were fetched yet. Run the update workflow again."));return}
 disp.forEach(function(i){var a=h("a","dp");a.href=i.l;a.target="_blank";a.rel="noopener";
  var r=h("div","row mono");r.appendChild(h("span","tg",tag(i)));r.appendChild(h("span","mute",ago(i.d)));a.appendChild(r);
  a.appendChild(h("h4","",i.t));a.appendChild(h("div","mono mute",i.s));d.appendChild(a)});
 var p=h("div","pills");p.appendChild(h("span","pill t","Top story"));p.appendChild(h("span","pill",hero.r));p.appendChild(h("span","pill",DN[hero.c]));
 var rot=h("span","mono mute");rot.id="rot";p.appendChild(rot);H.appendChild(p);H.appendChild(h("h1","hl",hero.t));
 if(hero.x)H.appendChild(h("p","sum",hero.x));
 var m=h("div","meta");m.appendChild(h("span","mono",hero.s));m.appendChild(h("span","mono mute","Published "+dmy(hero.d)+", "+hm(hero.d)+" UTC"));
 m.appendChild(h("span","mono acc","Collected "+ago(D.built)));m.appendChild(h("span","grow"));
 var sb=saveBtn(hero,"Save article");sb.className="btn";m.appendChild(sb);
 var rb=h("a","btn p","Read brief");rb.href=hero.l;rb.target="_blank";rb.rel="noopener";m.appendChild(rb);H.appendChild(m);rotLabel()}
function renderTop(){$("last").textContent="Last synced: "+dmy(D.built)+" · "+hm(D.built)+" UTC";renderHero()}
setInterval(function(){var n=Math.floor(Date.now()/ROT);if(n!=slot){slot=n;pick();renderHero();renderFeed()}rotLabel()},10000);
function filtered(){var q=S.q.toLowerCase(),rg=RANGES.filter(function(r){return r[0]==S.range})[0][2],noF=!S.q&&!S.region&&!S.domain&&!S.saved;
 var pool=S.saved?Object.keys(saved).map(function(k){return saved[k]}).sort(function(a,b){return b.d-a.d}):all;
 return pool.filter(function(i){if(noF&&used[i.l])return false;if(S.region&&i.r!=S.region)return false;if(S.domain&&i.c!=S.domain)return false;
  if(rg&&NOW-i.d>rg)return false;if(q&&(i.t+" "+i.s+" "+i.x+" "+i.r+" "+DN[i.c]).toLowerCase().indexOf(q)<0)return false;return true})}
function renderFeed(){var rows=filtered(),g=$("grid");g.textContent="";
 rows.slice(0,S.shown).forEach(function(i){var c=h("article","card");var b=h("div","cb"),r=h("div","row mono");
  r.appendChild(h("span","tg",tag(i)));r.appendChild(h("span","mute",ago(i.d)));b.appendChild(r);
  var t=h("h3");var a=h("a","",i.t);a.href=i.l;a.target="_blank";a.rel="noopener";t.appendChild(a);b.appendChild(t);if(i.x)b.appendChild(h("p","",i.x));c.appendChild(b);
  var f=h("div","cf");f.appendChild(h("span","",i.s));f.appendChild(saveBtn(i));c.appendChild(f);g.appendChild(c)});
 if(!rows.length)g.appendChild(h("div","empty",S.saved?"You have not saved any articles yet.":"No headlines match these filters."));
 $("more").hidden=rows.length<=S.shown;
 var fl=$("fl");fl.textContent="";var act=[["region",S.region],["domain",DN[S.domain]||""],["q",S.q?"“"+S.q+"”":""],["saved",S.saved?"Saved only":""]].filter(function(x){return x[1]});
 if(act.length){fl.appendChild(h("span","","Showing "+rows.length+" for:"));act.forEach(function(x){var b=h("button","ch",x[1]+"  ×");b.type="button";
  b.onclick=function(){if(x[0]=="q"){$("q").value="";S.q=""}else if(x[0]=="saved"){S.saved=false;$("savedBtn").setAttribute("aria-pressed",false)}else S[x[0]]="";S.shown=12;renderAll()};fl.appendChild(b)})}}
function renderRange(){var r=$("rng");r.textContent="";RANGES.forEach(function(x){var b=h("button","ch",x[1]);b.type="button";b.setAttribute("aria-pressed",S.range==x[0]);
 b.onclick=function(){S.range=x[0];S.shown=12;renderRange();renderFeed()};r.appendChild(b)})}
function toFeed(){location.hash="latest";$("latest").scrollIntoView()}
function renderRegions(){var r=$("rg");r.textContent="";Object.keys(REG).forEach(function(n){var cnt=all.filter(function(i){return i.r==n}).length;
 var b=h("button","rc");b.type="button";b.setAttribute("aria-pressed",S.region==n);var t=h("div","top2");t.appendChild(h("b","",n));t.appendChild(h("span","mono acc",String(cnt)));
 b.appendChild(t);b.appendChild(h("p","",REG[n]));b.onclick=function(){S.region=S.region==n?"":n;S.shown=12;renderAll();toFeed()};r.appendChild(b)})}
function renderDomains(){var r=$("dm");r.textContent="";D.domains.forEach(function(d){var n=all.filter(function(i){return i.c==d[0]}).length,b=h("button","ch",d[1]+"  "+n);b.type="button";
 b.title=d[0];b.setAttribute("aria-pressed",S.domain==d[0]);b.onclick=function(){S.domain=S.domain==d[0]?"":d[0];S.shown=12;renderAll();toFeed()};r.appendChild(b)})}
function list(el,rows,meta){var e=$(el);rows.forEach(function(i){var a=h("a","li");a.href=i.l;a.target="_blank";a.rel="noopener";a.appendChild(h("div","mono tg",tag(i)));
 a.appendChild(h("h4","",i.t));a.appendChild(h("div","mono mute",i.s+" · "+dmy(i.d)));e.appendChild(a)});if(!rows.length)e.appendChild(h("p","sub","Nothing fetched for this section yet."))}
var STOP="the a an and or of to in on for with from by at as is are be new how why what its it this that after over into says say will more than about up out can could via has have not you your their they just one two".split(" ");
function trending(){var T={};all.forEach(function(i){var w=i.t.toLowerCase().replace(/[^a-z0-9 ]/g," ").split(/\s+/).filter(function(x){return x.length>2&&STOP.indexOf(x)<0}),seenT={};
 for(var k=0;k<w.length;k++){[w[k],w[k]+" "+w[k+1]].forEach(function(t,n){if(n==1&&!w[k+1])return;if(n==0&&t.length<5)return;if(seenT[t])return;seenT[t]=1;(T[t]=T[t]||{t:t,bi:n,src:{},items:[]});T[t].src[i.s]=1;T[t].items.push(i)})}});
 var arr=Object.keys(T).map(function(k){var o=T[k];o.n=Object.keys(o.src).length;return o}).filter(function(o){return o.n>=2}).sort(function(a,b){return b.n*(1+b.bi)-a.n*(1+a.bi)||b.items[0].d-a.items[0].d});
 var out=[],usedI={};arr.forEach(function(o){if(out.length>=4)return;var it=o.items.filter(function(i){return !usedI[i.l]})[0];if(!it)return;usedI[it.l]=1;out.push({o:o,i:it})});return out}
function renderTrend(){var t=$("trend"),tr=trending();tr.forEach(function(x){var a=h("a","tcard");a.href=x.i.l;a.target="_blank";a.rel="noopener";
 a.appendChild(h("span","mono acc",x.o.n+" sources reporting"));a.appendChild(h("b","",x.o.t.replace(/\b\w/g,function(c){return c.toUpperCase()})));a.appendChild(h("span","d",x.i.t));t.appendChild(a)});
 if(!tr.length)t.appendChild(h("p","sub","Trends appear once several publishers cover the same topic."))}
function renderAll(){renderFeed();renderRegions();renderDomains()}
renderTop();renderRange();renderAll();renderTrend();persist();
var JQ={AE:"aerospace engineer",AG:"agricultural engineer",AR:"architect",BM:"biomedical engineer",BT:"biotechnology",CE:"civil engineer",CH:"chemical engineer",CS:"software engineer",CY:"chemist",DA:"data scientist",EC:"electronics engineer",EE:"electrical engineer",ES:"environmental engineer",EY:"ecologist",GE:"GIS engineer",GG:"geologist",IN:"instrumentation engineer",MA:"mathematician",ME:"mechanical engineer",MN:"mining engineer",MT:"metallurgical engineer",NM:"marine engineer",PE:"petroleum engineer",PH:"physicist",PI:"industrial engineer",RA:"robotics engineer",ST:"statistician",XE:"engineer",XH:"research analyst",XL:"life sciences"};
var J={domain:"",type:"All",shown:12},JT=["All","Remote","Internship","Part-time","Contract","Full-time","Government"],JOBS=D.jobs||[];
function jobsFiltered(){return JOBS.filter(function(j){if(J.domain&&j.c!=J.domain)return false;if(J.type=="Remote")return j.rem;if(J.type!="All")return j.ty==J.type;return true})}
function renderJobs(){
 var sel=$("jdom");if(!sel.options.length){var o=h("option","","All domains");o.value="";sel.appendChild(o);D.domains.forEach(function(d){var n=JOBS.filter(function(j){return j.c==d[0]}).length,p=h("option","",d[1]+" ("+n+")");p.value=d[0];sel.appendChild(p)});sel.onchange=function(){J.domain=sel.value;J.shown=12;renderJobs()}}
 var t=$("jtype");t.textContent="";JT.forEach(function(n){var b=h("button","ch",n);b.type="button";b.setAttribute("aria-pressed",J.type==n);b.onclick=function(){J.type=n;J.shown=12;renderJobs()};t.appendChild(b)});
 var q=JQ[J.domain]||"engineer",sl=q.replace(/[^a-z0-9]+/gi,"-").toLowerCase(),e=encodeURIComponent(q),s=$("jsearch");s.textContent="";s.appendChild(h("span","","Search “"+q+"” on:"));
 [["LinkedIn","https://www.linkedin.com/jobs/search/?keywords="+e],["Naukri","https://www.naukri.com/"+sl+"-jobs"],["Indeed India","https://in.indeed.com/jobs?q="+e],["Internshala","https://internshala.com/internships/keywords-"+sl+"/"],["Google Jobs","https://www.google.com/search?q="+encodeURIComponent(q+" jobs")+"&ibp=htl;jobs"]].forEach(function(x){var a=h("a","lk",x[0]);a.href=x[1];a.target="_blank";a.rel="noopener";s.appendChild(a)});
 var rows=jobsFiltered(),g=$("jgrid");g.textContent="";
 rows.slice(0,J.shown).forEach(function(j){var c=h("article","card job"),b=h("div","cb"),r=h("div","row mono");r.appendChild(h("span","tg",DN[j.c]));r.appendChild(h("span","mute",ago(j.d)));b.appendChild(r);
  var t2=h("h3");var a=h("a","",j.t);a.href=j.l;a.target="_blank";a.rel="noopener";t2.appendChild(a);b.appendChild(t2);
  b.appendChild(h("p","co",[j.co,j.loc].filter(Boolean).join(" · ")));var pl=h("div","jb");pl.appendChild(h("span","pill",j.ty));if(j.rem)pl.appendChild(h("span","pill t","Remote"));b.appendChild(pl);c.appendChild(b);
  var f=h("div","cf");f.appendChild(h("span","",j.s));var ap=h("a","acc","Apply →");ap.href=j.l;ap.target="_blank";ap.rel="noopener";f.appendChild(ap);c.appendChild(f);g.appendChild(c)});
 if(!rows.length)g.appendChild(h("div","empty","No live listings for this filter right now. Use the search buttons above to look on the big job sites."));
 $("jmore").hidden=rows.length<=J.shown}
$("jmore").onclick=function(){J.shown+=12;renderJobs()};
renderJobs();
var RES=["PH","CY","MA","XE","XL","BT","BM","GG","EY","ST"];
list("resL",all.filter(function(i){return RES.indexOf(i.c)>=0}).slice(0,3));
list("indL",all.filter(function(i){return i.n}).slice(0,3));
function tick(){var m=Math.max(0,Math.floor((Date.now()/1000-D.built)/60));
 $("next").textContent="Updated "+(m<1?"just now":m<60?m+" min ago":Math.floor(m/60)+" h ago")+" · checks for new data every few minutes · "+D.sources+" sources"+(m>30?" · waiting for next sync":"")}
function check(manual){fetch(location.pathname+"?c="+Date.now(),{cache:"no-store"}).then(function(r){return r.text()}).then(function(t){var m=t.match(/"built":\s*(\d+)/);
 if(m&&+m[1]>D.built){location.replace(location.pathname+"?v="+m[1]+location.hash)}else if(manual){var b=$("sync"),o=b.textContent;b.textContent="Up to date";setTimeout(function(){b.textContent=o},2000)}}).catch(function(){})}
tick();setInterval(tick,30000);setInterval(check,180000);document.addEventListener("visibilitychange",function(){if(!document.hidden)check()});
$("q").oninput=function(e){S.q=e.target.value.trim();S.shown=12;renderFeed()};
$("q").onkeydown=function(e){if(e.key=="Enter")toFeed()};
$("more").onclick=function(){S.shown+=12;renderFeed()};
$("sync").onclick=function(){check(true)};
$("savedBtn").onclick=function(){S.saved=!S.saved;this.setAttribute("aria-pressed",S.saved);this.classList.toggle("on",S.saved);S.shown=12;renderFeed();if(S.saved)toFeed()};
document.querySelectorAll("#nav a").forEach(function(a){a.onclick=function(){document.querySelectorAll("#nav a").forEach(function(x){x.removeAttribute("aria-current")});a.setAttribute("aria-current","true")}});
</script></body></html>"""

if __name__ == "__main__":
    main()
