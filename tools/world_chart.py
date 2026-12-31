"""Draw the gain of each test country from docs/world-staples-countries.csv as an SVG.

Standard library only. python tools/world_chart.py
"""

import csv
import html
import json
from pathlib import Path

TABLE = Path("docs/world-staples-countries.csv")
RESULT = Path("docs/world-staples-results.json")
IMAGE = Path("assets/world-staples.svg")
COLORS = {"beats": "#257de0", "loses": "#ec4647", "cannot tell": "#8a8a8a", "too short": "#8a8a8a"}
NAMES = dict(pair.split("=") for pair in (
    "AFG=Afghanistan|AGO=Angola|ARG=Argentina|ARM=Armenia|BDI=Burundi|BEN=Benin|BFA=Burkina Faso|"
    "BGD=Bangladesh|BOL=Bolivia|BTN=Bhutan|CAF=Central African Rep.|CHN=China|CIV=Côte d'Ivoire|"
    "CMR=Cameroon|COD=DR Congo|COG=Congo|COL=Colombia|CPV=Cabo Verde|DJI=Djibouti|"
    "DOM=Dominican Rep.|DZA=Algeria|ECU=Ecuador|EGY=Egypt|ETH=Ethiopia|GHA=Ghana|GIN=Guinea|"
    "GMB=Gambia|GNB=Guinea-Bissau|GTM=Guatemala|HND=Honduras|HTI=Haiti|IDN=Indonesia|IND=India|"
    "IRN=Iran|IRQ=Iraq|JOR=Jordan|JPN=Japan|KAZ=Kazakhstan|KEN=Kenya|KGZ=Kyrgyzstan|KHM=Cambodia|"
    "LAO=Laos|LBN=Lebanon|LBR=Liberia|LBY=Libya|LKA=Sri Lanka|LSO=Lesotho|MDA=Moldova|"
    "MDG=Madagascar|MEX=Mexico|MLI=Mali|MMR=Myanmar|MNG=Mongolia|MOZ=Mozambique|MRT=Mauritania|"
    "MWI=Malawi|NAM=Namibia|NER=Niger|NGA=Nigeria|NIC=Nicaragua|NPL=Nepal|PAK=Pakistan|PAN=Panama|"
    "PER=Peru|PHL=Philippines|PRY=Paraguay|PSE=Palestine|RUS=Russia|RWA=Rwanda|SDN=Sudan|"
    "SEN=Senegal|SLE=Sierra Leone|SLV=El Salvador|SOM=Somalia|SSD=South Sudan|SWZ=Eswatini|"
    "SYR=Syria|TCD=Chad|TGO=Togo|TJK=Tajikistan|TLS=Timor-Leste|TUR=Türkiye|TZA=Tanzania|"
    "UGA=Uganda|UKR=Ukraine|VNM=Viet Nam|YEM=Yemen|ZAF=South Africa|ZMB=Zambia|ZWE=Zimbabwe").split("|"))


def draw(rows, mean, low=-20, high=22):
    rows = sorted(rows, key=lambda r: -float(r["gain"]))
    left, right, top, step, width = 138, 404, 108, 19, 420
    bottom = top + step * len(rows)

    def x(value):
        return left + (min(max(value, low), high) - low) / (high - low) * (right - left)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {bottom + 62}" '
        'font-family="system-ui, sans-serif" font-size="13" role="img" '
        'aria-label="Gain over today\'s price in each test country, with 90% intervals">',
        f'<rect width="{width}" height="{bottom + 62}" fill="#ffffff"/>',
        '<text x="12" y="24" font-size="16" font-weight="600" fill="#191919">'
        "Does the method beat “no change”?</text>",
        '<text x="12" y="44" fill="#666666">Share of the miss removed, three months ahead.</text>',
        '<text x="12" y="61" fill="#666666">Countries the model never saw. Lines: 90% intervals.</text>',
    ]
    place = 12
    for verdict, text in (("beats", "beats"), ("cannot tell", "cannot tell"), ("loses", "loses")):
        count = sum(r["verdict"] == verdict for r in rows)
        out.append(f'<circle cx="{place + 5}" cy="79" r="5" fill="{COLORS[verdict]}"/>')
        out.append(f'<text x="{place + 15}" y="83.5" fill="#191919">{text}: {count}</text>')
        place += 48 + 7 * len(text)
    for value in range(-20, high + 1, 10):
        zero = value == 0
        out.append(f'<line x1="{x(value):.1f}" x2="{x(value):.1f}" y1="{top - 6}" y2="{bottom}" '
                   f'stroke="{"#666666" if zero else "#e7e7e7"}" stroke-width="1"/>')
        if value % 20 == 0:
            out.append(f'<text x="{x(value):.1f}" y="{bottom + 16}" text-anchor="middle" '
                       f'fill="#666666">{value:+d}%</text>'.replace("+0%", "0%"))
    for n, r in enumerate(rows):
        y, color, value = top + step * n + step / 2, COLORS[r["verdict"]], float(r["gain"])
        name = html.escape(NAMES.get(r["iso3"], r["iso3"]))
        out.append(f'<text x="{left - 8}" y="{y + 4.5:.1f}" text-anchor="end" fill="#191919">{name}</text>')
        if r["low"]:
            out.append(f'<line x1="{x(float(r["low"])):.1f}" x2="{x(float(r["high"])):.1f}" y1="{y}" '
                       f'y2="{y}" stroke="{color}" stroke-width="2" stroke-opacity="0.45"/>')
        out.append(f'<circle cx="{x(value):.1f}" cy="{y}" r="4.5" fill="{color}" stroke="#ffffff" '
                   f'stroke-width="1"><title>{name}: {value:+.1f}%, {r["verdict"]}</title></circle>')
    out.append(f'<text x="12" y="{bottom + 36}" fill="#191919">Mean of countries: {mean["gain"]:+.1f}% '
               f'({mean["low"]:+.1f} to {mean["high"]:+.1f}).</text>')
    out.append(f'<text x="12" y="{bottom + 53}" fill="#666666">No line: under 36 months, no verdict. Data: WFP, CC BY-IGO.</text>')
    out.append("</svg>")
    return "\n".join(out) + "\n"


def main():
    with open(TABLE, encoding="utf-8", newline="") as file:
        rows = list(csv.DictReader(file))
    result = json.loads(RESULT.read_text(encoding="utf-8"))
    IMAGE.write_text(draw(rows, result["world"][result["method"]]), encoding="utf-8")


if __name__ == "__main__":
    main()
