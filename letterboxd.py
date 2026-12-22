import base64, os, re, textwrap, urllib.request
import xml.etree.ElementTree as ET
from datetime import date, datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from html import escape, unescape

USER = os.environ["LETTERBOXD_USER"]
MAX = 6
NS = {"l": "https://letterboxd.com"}

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (readme-bot)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()

def parse(xml):
    out = []
    for it in ET.fromstring(xml).iter("item"):
        if not it.findtext("guid", "").startswith("letterboxd-review"):
            continue
        desc = it.findtext("description", "")
        img = re.search(r'<img src="([^"]+)"', desc)
        ps = [unescape(re.sub(r"<[^>]+>", " ", p)).strip()
              for p in re.findall(r"<p>(.*?)</p>", desc, re.S) if "<img" not in p]
        if any("may contain spoilers" in p for p in ps):
            ps = ["(reseña con spoilers)"]
        f = lambda k: it.findtext("l:" + k, "", NS)
        out.append(dict(
            title=f("filmTitle"), year=f("filmYear"), rating=float(f("memberRating") or 0),
            liked=f("memberLike") == "Yes", watched=f("watchedDate"),
            text=" ".join(ps), poster=img.group(1) if img else None))
        if len(out) == MAX:
            break
    return out

NAME = "Cesar Martinez"
BIO = ["fak bro", "@xenredda on ig"]
PLACE = "mex  ·  xenredda.me"

STATS = {"Films": "18", "This year": "12", "Following": "2", "Followers": "0"}
BASE = datetime(2026, 12, 22, 18, 30, tzinfo=timezone(timedelta(hours=-6)))

def get_stats(xml):
    year, this_year, new = str(date.today().year), 0, set()
    for it in ET.fromstring(xml).iter("item"):
        f = lambda k: it.findtext("l:" + k, "", NS)
        if not f("filmTitle"):
            continue
        this_year += f("watchedDate").startswith(year)
        pub = it.findtext("pubDate")
        if pub and parsedate_to_datetime(pub) >= BASE and f("rewatch") != "Yes":
            new.add((f("filmTitle"), f("filmYear")))
    return dict(STATS, **{"Films": str(int(STATS["Films"]) + len(new)),
                          "This year": str(this_year)})

def header(stats):
    out = ['<circle cx="60" cy="62" r="40" fill="#456"/><circle cx="60" cy="52" r="14" fill="#678"/>'
           '<path d="M34 92q4-22 26-22t26 22q-26 20-52 0" fill="#678"/>',
           f'<text x="115" y="38" class="t">{escape(NAME)}</text>']
    for i, line in enumerate(BIO):
        out.append(f'<text x="115" y="{60+19*i}" class="r">{escape(line)}</text>')
    out.append(f'<text x="115" y="104" class="m">{escape(PLACE)}</text>')
    for i, (label, value) in enumerate(stats.items()):
        x = 355 + 70 * i
        out.append(f'<text x="{x}" y="58" text-anchor="middle" class="t">{escape(value)}</text>'
                   f'<text x="{x}" y="76" text-anchor="middle" fill="#789" font-size="9">{label.upper()}</text>')
    return "".join(out)

def render(reviews, stats=STATS):
    y, body = 50, []
    for r in reviews:
        lines = textwrap.wrap(r["text"], 62)
        if len(lines) > 3:
            lines = lines[:3]
            lines[2] += "…"
        h = max(137, 100 + 22 * len(lines))
        if r["poster"]:
            data = base64.b64encode(get(r["poster"])).decode()
            body.append(f'<image x="20" y="{y}" width="70" height="105" href="data:image/jpeg;base64,{data}"/>')
        title = r["title"] if len(r["title"]) <= 44 else r["title"][:43] + "…"
        stars = "★" * int(r["rating"]) + ("½" if r["rating"] % 1 else "")
        heart = ' <tspan fill="#ff8000">♥</tspan>' if r["liked"] else ""
        when = date.fromisoformat(r["watched"]).strftime("%d %b %Y") if r["watched"] else ""
        body.append(f'<text x="108" y="{y+20}" class="t">{escape(title)} <tspan class="m">{r["year"]}</tspan></text>')
        body.append(f'<text x="108" y="{y+47}" class="s">{stars}{heart} <tspan class="m" dx="6">{"Watched " + when if when else ""}</tspan></text>')
        for i, line in enumerate(lines):
            body.append(f'<text x="108" y="{y+76+22*i}" class="r">{escape(line)}</text>')
        y += h
        body.append(f'<path d="M20 {y-16}H600" stroke="#303840"/>')
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="620" height="{y+120}" viewBox="0 0 620 {y+120}">'
            '<style>text{font-family:Helvetica,Arial,sans-serif}.t{font:bold 19px Georgia,serif;fill:#fff}'
            '.m{font:13px Helvetica,Arial,sans-serif;fill:#789}.s{font-family:DejaVu Sans,Segoe UI Symbol,sans-serif;font-size:16px;fill:#00c030}.r{font-size:14px;fill:#9ab}</style>'
            f'<rect width="620" height="{y+120}" rx="8" fill="#14181c"/>'
            + header(stats) + '<g transform="translate(0,120)">'
            '<text x="20" y="27" class="m">RECENT REVIEWS</text><path d="M20 36H600" stroke="#456"/>'
            + "".join(body) + "</g></svg>")

if __name__ == "__main__":
    xml = get(f"https://letterboxd.com/{USER}/rss/")
    reviews = parse(xml)
    if not reviews:
        raise SystemExit("No encontré reseñas; no se modifica la tarjeta.")
    with open("letterboxd.svg", "w", encoding="utf-8") as fh:
        fh.write(render(reviews, get_stats(xml)))
