"""Lay out the scoreboard once and write it as Markdown and as plain HTML.

Text from forecast files is untrusted, so every string is escaped in both formats.
The HTML has no script and loads nothing from the web.
"""

import csv
import io
import re
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date
from html import escape

FOLDER = "../"  # The pages live in docs/, one step below the forecasts.
CITIES = {
    "belem": "Belém", "brasilia": "Brasília", "cuiaba": "Cuiabá", "florianopolis": "Florianópolis",
    "goiania": "Goiânia", "joao-pessoa": "João Pessoa", "macapa": "Macapá", "maceio": "Maceió",
    "rio-de-janeiro": "Rio de Janeiro", "sao-luis": "São Luís", "sao-paulo": "São Paulo", "vitoria": "Vitória",
}
RECENT = 2  # Target months with a result that are listed one by one.


@dataclass
class Link:
    text: str
    href: str


@dataclass
class Bold:
    text: str


@dataclass
class Range:
    """A range of price changes in percent, drawn as a small strip in HTML."""

    low: float
    high: float
    point: float
    actual: float | None = None

    @property
    def text(self):
        return f"{percent(self.low, True)[:-1]} to {percent(self.high, True)}"


@dataclass
class Table:
    head: list
    rows: list
    numbers: tuple = ()  # Columns aligned to the right.
    folded: str = ""  # In HTML, hide the table behind this line because bars show the same.


@dataclass
class Bars:
    """Average misses. The first bar is the forecast, the others are the guesses."""

    title: str
    rows: list


@dataclass
class Details:
    summary: str
    blocks: list


@dataclass
class Text:
    kind: str  # title, heading, small heading, banner, paragraph or item
    parts: list = field(default_factory=list)


def csv_text(lines):
    out = io.StringIO()
    csv.writer(out, lineterminator="\n").writerows(lines)
    return out.getvalue()


# --- Words ------------------------------------------------------------------


def plural(count, one, many=None):
    return f"{count:,} {one if count == 1 else many or one + 's'}"


def percent(value, sign=False, digits=1):
    text = f"{float(value):{'+' if sign else ''}.{digits}f}"
    # Avoid a zero with a minus sign.
    return (text.lstrip("+-") if float(text) == 0 else text) + "%"


def month_name(month):
    return f"{date.fromisoformat(month + '-01'):%B %Y}"


def describe(row):
    name = ", ".join(row.key)
    if row.removed:
        return f"{name}: {row.removed}"
    return f"{name}: " + "; ".join(
        f"{column} was {first}, now {now or 'blank'}" for column, first, now in row.changes
    )


def linker(files, replay):
    """Link only to files a reader can open, so no page has a dead link."""
    return lambda path: Link(path, FOLDER + path) if files[path].exists and not replay else path


# --- Layout -----------------------------------------------------------------


def compose(files, summaries, other, problems, today, guesses, gain_verdict, replay="", recent=RECENT):
    """Return the blocks of the page."""
    file_link = linker(files, replay)
    entries = [e for s in summaries.values() for e in s["entries"]]
    rows = [row for file in files.values() for row in file.rows.values()]
    count = Counter(e.state for e in entries)
    bad = [row for row in rows if row.status in ("changed", "removed")]
    blocks = [Text("title", ["PriceCast scoreboard" + (": replay of the past" if replay else "")])]
    if replay:
        blocks.append(Text("banner", [Bold("These are not real forecasts. "), replay]))
    lead = [Bold(f"{plural(len(entries), 'forecast')} on record, {count['scored']:,} with a result. ")]
    waiting = sorted({e.row.values["month"] for e in entries if e.state == "pending"})
    if waiting and not count["scored"]:
        due = waiting[0]
        lead.append(
            f"The first can be checked when the prices for {month_name(due)} are published, "
            "usually by the middle of the month after. "
        )
    lead.append(
        f"{plural(len(bad), 'forecast')} changed or removed since the first commit. "
        "The scores below use the first version."
        if bad
        else "None of them was changed or removed since its first commit."
    )
    blocks.append(Text("paragraph", lead))
    blocks.append(Text("paragraph", [
        f"Checked on {today.day} {today:%B %Y} (UTC). ",
        Link("How the scoreboard works", "scoreboard-guide.md"), ".",
    ]))
    for problem in problems:
        blocks.append(Text("banner", [Bold("Missing prices. "), problem]))
    if count["scored"]:
        blocks += results(summaries, guesses, gain_verdict)
        blocks += ranges(summaries)
        blocks += chances(summaries)
    blocks += listing(summaries, "pending", "Waiting for a price", None)
    if count["scored"]:
        blocks += listing(summaries, "scored", "Forecast by forecast", recent)
    blocks += tampering(files, bad, file_link, bool(replay))
    out = [e for e in entries if e.state == "not counted"]
    if out or other:
        blocks.append(Text("heading", ["Not counted"]))
        reasons = defaultdict(list)
        for e in out:
            reasons[e.row.path, e.reason].append(e.row.values.get("product", ""))
        table = [[file_link(path), ", ".join(names), reason] for (path, reason), names in reasons.items()]
        table += [[file_link(path), "All", reason] for path, reason in other.items()]
        blocks.append(Table(["File", "Forecasts", "Why"], table))
    notes = defaultdict(set)
    for e in entries:
        for note in e.notes:
            notes[e.row.path, note].add(e.row.values.get("product", ""))
    if notes:
        blocks.append(Text("heading", ["Notes on the record"]))
        blocks.append(Table(
            ["File", "Forecasts", "Note"],
            [[file_link(path), str(len(names)), note] for (path, note), names in sorted(notes.items())],
        ))
    return blocks


def results(summaries, guesses, gain_verdict):
    blocks = [Text("heading", ["How far off were they?"]), Text("paragraph", [
        "The average distance from the published price. Lower is better. "
        "A useful forecast beats all three guesses."
    ])]
    table, bars = [], []
    for name, s in summaries.items():
        if not s["scored"]:
            continue
        months = len({e.f["month"] for e in s["scored"]})
        first = next(iter(s["guesses"].values()))
        cells = [name, f"{len(s['scored']):,}", str(months), percent(first[1], digits=2)]
        shown = [(name, first[1])]
        for guess, title in guesses.items():
            if guess not in s["guesses"]:
                cells.append("n/a")
                continue
            n, own, theirs, _ = s["guesses"][guess]
            text = percent(theirs, digits=2)
            cells.append(text if n == len(s["scored"]) else f"{text} (forecast {percent(own, digits=2)} on the same {n:,})")
            shown.append((title, theirs))
        table.append(cells)
        bars.append(Bars(f"{name}: {plural(len(s['scored']), 'forecast')} for {plural(months, 'month')}", shown))
    blocks += bars
    blocks.append(Table(["Model", "Forecasts", "Months", "Forecast", *guesses.values()], table, (1, 2, 3, 4, 5, 6), "The same numbers as a table"))
    verdicts = []
    for name, s in summaries.items():
        for guess, (_, _, _, gain) in s["guesses"].items():
            span = f"{gain.low:+.2f} to {gain.high:+.2f}" if gain.spread else "n/a"
            verdicts.append([f"{name} against {guesses[guess].lower()}", f"{gain.value:+.2f}", span, gain_verdict(gain)])
    blocks.append(Text("paragraph", ["How many points the forecast gained, and whether luck could explain it:"]))
    blocks.append(Table(["Comparison", "Gain", "95% range", "Verdict"], verdicts, (1, 2)))
    warned = [
        [name, f"{s['jumps']:,}", f"{s['caught']:,}", f"{s['jumps'] - s['caught']:,}", f"{s['warned'] - s['caught']:,}"]
        for name, s in summaries.items() if s["scored"]
    ]
    blocks.append(Text("small heading", ["Price jumps"]))
    blocks.append(Table(["Model", "Jumps", "Caught", "Missed", "False alarms"], warned, (1, 2, 3, 4)))
    return blocks


def skill_text(penalty):
    """Return cells: own penalty, the penalty of the price history and the skill."""
    if not penalty:
        return ["n/a", "n/a", "n/a"]
    own, usual, gain, _ = penalty
    return [f"{own:.3g}", f"{usual:.3g}", "n/a" if gain is None else percent(100 * gain, True, 0)]


def ranges(summaries):
    cover, cost = [], []
    for name, s in summaries.items():
        for level, inside, verdict, penalty in s["ranges"]:
            span = f"{max(100 * inside.low, 0):.0f}% to {min(100 * inside.high, 100):.0f}%" if inside.spread else "n/a"
            cover.append([f"{name}, {level}% range", percent(100 * inside.value), span, verdict])
            cost.append([f"{name}, {level}% range", *skill_text(penalty)])
    if not cover:
        return []
    return [
        Text("heading", ["Are the ranges honest?"]),
        Text("paragraph", ["An 80% range should hold the real price 8 times in 10."]),
        Table(["Model", "Covered", "95% range", "Verdict"], cover, (1, 2)),
        Text("paragraph", [
            "The interval score is the width of the range plus a fine for each miss, in percent of the price. "
            "Lower is better: a good range is narrow and rarely wrong. History is the score of a range "
            "made only from past price changes. A skill of 0% is a tie with it."
        ]),
        Table(["Model", "Interval score", "History", "Skill"], cost, (1, 2, 3)),
    ]


def chances(summaries):
    table, details = [], []
    for name, s in summaries.items():
        for jump, n, penalty, groups in s["chances"]:
            label = f"{name}, rise of {jump}%"
            table.append([label, f"{n:,}", *skill_text(penalty)])
            details.append(Details(label, [Table(
                ["Chance given", "Forecasts", "Average", "Happened"],
                [[f"{low}% to {high}%", f"{size:,}", percent(100 * said), percent(100 * happened / size)]
                 for low, high, size, said, happened in groups],
                (1, 2, 3),
            )]))
    if not table:
        return []
    return [
        Text("heading", ["Are the chances right?"]),
        Text("paragraph", [
            "The Brier score is the squared gap between the chance given and what happened (1 for a jump, 0 for none). "
            "Lower is better: 0 is perfect, and saying 50% every time gives 0.25. "
            "History is the score of always giving the share of past jumps."
        ]),
        Table(["Model", "Forecasts", "Brier score", "History", "Skill"], table, (1, 2, 3, 4)),
        Text("paragraph", ["When a model says 30%, it should happen about 3 times in 10:"]),
        *details,
    ]


def change(value, today):
    return 100 * (float(value) / float(today) - 1)


def listing(summaries, state, title, recent):
    blocks = []
    for name, s in summaries.items():
        groups = defaultdict(list)
        for e in s["entries"]:
            if e.state == state:
                groups[e.row.values["month"]].append(e)
        for month in sorted(groups, reverse=True)[:recent]:
            part = sorted(groups[month], key=lambda e: (e.place, e.row.path, e.row.values["product"]))
            has_range = any(e.ranges for e in part)
            jumps = {e.jump for e in part if e.chance is not None}
            head = ["Forecast", "Change"] + ["Range"] * has_range
            head += [f"Chance of +{jump}%" for jump in jumps if len(jumps) == 1] + ["Result"] * (state == "scored")
            rows = []
            for e in part:
                today, product = e.f["today"] if e.f.get("today") else None, e.row.values["product"]
                place = CITIES.get(e.place, e.place.replace("-", " ").title())
                label = product if e.product == "Cesta" else f"{product}, {place}"
                if not today:
                    rows.append([label, f"n/a ({e.reason})"] + ["n/a"] * (len(head) - 2))
                    continue
                actual = change(e.f["actual"], today) if e.f["actual"] else None
                point = change(e.f["forecast"], today)
                cells = [label, percent(point, True)]
                if has_range:
                    widest = max(e.ranges, default=None)
                    cells.append(Range(change(widest[1], today), change(widest[2], today), point, actual) if widest else "n/a")
                if len(jumps) == 1:
                    cells.append("n/a" if e.chance is None else percent(100 * e.chance, digits=0))
                if state == "scored":
                    cells.append(percent(actual, True))
                rows.append(cells)
            numbers = tuple(i for i in range(1, len(head)) if head[i] != "Range")
            blocks.append(Details(f"{name}, {month_name(month)}: {plural(len(part), 'forecast')}", [Table(head, rows, numbers)]))
    if not blocks:
        return []
    text = "Changes are measured from the last price known on the day of the forecast."
    if any(isinstance(cell, Range) for b in blocks for row in b.blocks[0].rows for cell in row):
        text += " In the strips, the bar is the range, the dot is the forecast and the vertical line is no change."
        if state == "scored":
            text += " The diamond is the real result."
    return [Text("heading", [title]), Text("paragraph", [text]), *blocks]


def tampering(files, bad, file_link, short):
    blocks = [Text("heading", ["Has anyone changed a forecast?"])]
    if bad:
        blocks.append(Table(
            ["File", "What happened", "First commit"],
            [[file_link(row.path), describe(row), row.commit[:7]] for row in bad],
        ))
    else:
        blocks.append(Text("paragraph", ["No. Every committed row still has its first values."]))
    late = Counter(
        (file.path, name, str(day), "used" if ok else "ignored, too late")
        for file in files.values() for row in file.rows.values() for name, (_, day, ok) in row.filled.items()
    )
    if late:
        blocks.append(Text("small heading", ["Blanks filled in after the first commit"]))
        blocks.append(Table(
            ["File", "Column", "Date", "Rows", "Decision"],
            [[file_link(path), name, day, str(n), decision] for (path, name, day, decision), n in late.items()],
        ))
    problems = [[file.path, file.problem] for file in files.values() if file.problem]
    if problems:
        blocks.append(Text("small heading", ["Files with errors"]))
        blocks.append(Table(["File", "Error"], problems))
    table = []
    for file in files.values():
        states, commits = Counter(row.status for row in file.rows.values()), defaultdict(int)
        for row in file.rows.values():
            commits[row.commit[:7] or "none", str(row.committed or "not yet"), str(row.landed or "not yet")] += 1
        for (name, committed, landed), size in commits.items():
            note = ", ".join(f"{n} {state}" for state, n in states.items())
            table.append([file_link(file.path), str(size), name, committed, landed, note])
    if short and len(table) > 12:
        table = table[:6] + table[-6:]
    head = ["File", "Rows", "First commit", "Committed", "Joined", "State"]
    blocks.append(Details(f"The record: {plural(len(files), 'file')}", [Table(head, table, (1,))]))
    return blocks


# --- Markdown ---------------------------------------------------------------


def md(part):
    if isinstance(part, Link):
        return f"[{md(part.text)}]({part.href.replace(' ', '%20').replace(')', '%29')})"
    if isinstance(part, Bold):
        body = part.text.rstrip()
        return f"**{md(body)}**" + part.text[len(body):]
    if isinstance(part, Range):
        return part.text
    text = escape(re.sub(r"\s", " ", clean(part)), quote=False)
    return re.sub(r"([\\|\[\]*_`])", r"\\\1", text)


def clean(text):
    """Make any file name printable, even one that is not valid Unicode."""
    return str(text).encode("utf-8", "replace").decode("utf-8")


def markdown(blocks):
    marks = {"title": "# ", "heading": "## ", "small heading": "### ", "banner": "> ", "paragraph": ""}
    lines = []
    for block in blocks:
        if isinstance(block, Text):
            lines += [(marks[block.kind] + "".join(md(p) for p in block.parts)).rstrip(), ""]
        elif isinstance(block, Table):
            lines.append("| " + " | ".join(md(cell) for cell in block.head) + " |")
            lines.append("| " + " | ".join("---:" if i in block.numbers else "---" for i in range(len(block.head))) + " |")
            lines += ["| " + " | ".join(md(cell) for cell in row) + " |" for row in block.rows]
            lines.append("")
        elif isinstance(block, Details):
            lines += ["<details>", f"<summary>{escape(clean(block.summary))}</summary>", ""]
            lines += [*markdown(block.blocks).splitlines(), "", "</details>", ""]
    return re.sub(r"\n{3,}", "\n\n", "\n".join(lines)).rstrip("\n") + "\n"


# --- HTML -------------------------------------------------------------------

STYLE = """
:root{color-scheme:light dark;--back:#fff;--ink:#191919;--soft:#666;--line:#e2e2e2;--mark:#257de0;--quiet:#b9b9b9;--note:#f4f4f1}
@media(prefers-color-scheme:dark){:root{--back:#191919;--ink:#efefef;--soft:#a6a6a6;--line:#3a3a3a;--mark:#338ced;--quiet:#6d6d6d;--note:#262626}}
*{box-sizing:border-box}
body{margin:0 auto;max-width:46rem;padding:1.25rem 1rem 3rem;background:var(--back);color:var(--ink);font:1rem/1.55 system-ui,sans-serif}
h1{font-size:1.6rem;line-height:1.2;margin:.5rem 0 1rem}h2{font-size:1.2rem;margin:2.2rem 0 .5rem}h3{font-size:1rem;margin:1.4rem 0 .4rem}
p{margin:.5rem 0 .9rem}a{color:inherit;text-underline-offset:.15em}
.banner{background:var(--note);padding:.7rem .9rem;border-radius:.4rem}
.wide{overflow-x:auto;margin:.6rem 0 1rem}
table{border-collapse:collapse;width:100%;font-size:.86rem;line-height:1.35}
th{font-weight:600;color:var(--soft);vertical-align:bottom}
th,td{text-align:left;padding:.42rem .5rem .42rem 0;border-bottom:1px solid var(--line);vertical-align:top}
td{overflow-wrap:break-word;min-width:3.2rem}td:first-child{min-width:5rem}.r{white-space:nowrap}
.n{text-align:right;font-variant-numeric:tabular-nums;white-space:nowrap}
th.n,.w{white-space:normal}
details{border-bottom:1px solid var(--line)}summary{cursor:pointer;padding:.65rem 0;font-weight:600}
svg{display:block;margin-top:.2rem}
.bars{display:grid;grid-template-columns:max-content 1fr;gap:.3rem .8rem;align-items:center;font-size:.86rem;margin:.4rem 0 1.2rem}
.bars i{display:inline-block;height:.7rem;border-radius:0 4px 4px 0;background:var(--quiet);vertical-align:middle;margin-right:.5rem}
.bars .own{background:var(--mark)}
"""


def strip(r):
    """Draw a range on a fixed scale from -20% to +30%, so rows can be compared."""
    def x(value):
        return round(4 + 92 * (min(max(value, -20), 30) + 20) / 50, 1)

    title = f"Range {r.text}, forecast {percent(r.point, True)}"
    shapes = [
        f'<line x1="{x(0)}" x2="{x(0)}" y1="0" y2="14" stroke="var(--soft)"/>',
        f'<rect x="{x(r.low)}" y="5" width="{max(round(x(r.high) - x(r.low), 1), 1)}" height="4" rx="2" fill="var(--quiet)"/>',
        f'<circle cx="{x(r.point)}" cy="7" r="4" fill="var(--mark)" stroke="var(--back)" stroke-width="1.5"/>',
    ]
    if r.actual is not None:
        a = x(r.actual)
        title += f", result {percent(r.actual, True)}"
        shapes.append(f'<path d="M{a} 2l5 5-5 5-5-5z" fill="none" stroke="var(--ink)" stroke-width="1.5"/>')
    return (
        f'{r.text}<svg width="100" height="14" viewBox="0 0 100 14" role="img"><title>{escape(title)}</title>{"".join(shapes)}</svg>'
    )


def web(part):
    if isinstance(part, Link):
        return f'<a href="{escape(clean(part.href))}">{web(part.text)}</a>'
    if isinstance(part, Bold):
        return f"<strong>{web(part.text)}</strong>"
    if isinstance(part, Range):
        return strip(part)
    return escape(clean(part))


def body(blocks):
    tags = {"title": "h1", "heading": "h2", "small heading": "h3", "paragraph": "p"}
    lines = []
    for block in blocks:
        if isinstance(block, Text):
            text = "".join(web(part) for part in block.parts)
            tag = tags.get(block.kind)
            lines.append(f"<{tag}>{text}</{tag}>" if tag else f'<p class="banner">{text}</p>')
        elif isinstance(block, Table):
            def cell(tag, i, part):
                long = " w" if len(str(part)) > 24 and not isinstance(part, Range) else ""
                return f'<{tag} class="n{long}">{web(part)}</{tag}>' if i in block.numbers else f"<{tag}{' class=r' if isinstance(part, Range) else ''}>{web(part)}</{tag}>"

            if block.folded:
                lines.append(f"<details><summary>{web(block.folded)}</summary>")
            lines.append('<div class="wide"><table>')
            lines.append("<tr>" + "".join(f'<th{" class=n" if i in block.numbers else ""}>{web(h)}</th>' for i, h in enumerate(block.head)) + "</tr>")
            lines += ["<tr>" + "".join(cell("td", i, part) for i, part in enumerate(row)) + "</tr>" for row in block.rows]
            lines.append("</table></div>" + "</details>" * bool(block.folded))
        elif isinstance(block, Bars):
            top = max(float(value) for _, value in block.rows) or 1
            lines.append(f'<h3>{web(block.title)}</h3><div class="bars">')
            for i, (name, value) in enumerate(block.rows):
                size = f'<i{" class=own" if not i else ""} style="width:{70 * float(value) / top:.1f}%"></i>'
                lines.append(f"<span>{web(name)}</span><span>{size}{percent(value, digits=2)}</span>")
            lines.append("</div>")
        elif isinstance(block, Details):
            lines += [f"<details><summary>{web(block.summary)}</summary>", *body(block.blocks), "</details>"]
    return lines


def html(blocks):
    title = "".join(web(part) for part in blocks[0].parts)
    return "\n".join([
        "<!DOCTYPE html>", '<html lang="en">', "<head>", '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width, initial-scale=1">',
        f"<title>{title}</title>", f"<style>{STYLE}</style>", "</head>", "<body>",
        *body(blocks), "</body>", "</html>", "",
    ])
