"""Turn published Monday cards into passive, data-preserving HTML views."""
from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from decimal import Decimal
from html import escape
import re


_NUMBER = re.compile(
    r"(?:(?P<sign>[+−-])\s*)?"
    r"(?:(?P<currency>[$€£¥]|(?:USD|EUR|GBP|CAD|AUD|NZD|JPY|CNY|INR|CHF)(?=\s))"
    r"\s*(?P<currency_sign>[+−-])?\s*)?"
    r"(?P<value>(?:[1-9][0-9]{0,2}(?:,[0-9]{3}){1,4}|0|[1-9][0-9]{0,14})(?:\.[0-9]{1,6})?"
    r"|\.[0-9]{1,6})"
    r"(?:\s*(?P<unit>%|°[CF]|[a-zA-Z]+(?:[ /-][a-zA-Z]+){0,2}))?"
)
_TIME_OR_DATE_UNIT = re.compile(
    r"(?:am|pm|utc|gmt|est|edt|cst|cdt|mst|mdt|pst|pdt|(?-i:AD|BC|CE|BCE)|"
    r"jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|"
    r"aug(?:ust)?|sep(?:t(?:ember)?)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?|"
    r"mon(?:day)?|tue(?:sday)?|wed(?:nesday)?|thu(?:rsday)?|fri(?:day)?|"
    r"sat(?:urday)?|sun(?:day)?)(?: [a-zA-Z]+){0,2}|(?:st|nd|rd|th)",
    re.I,
)
_IDENTIFIER = re.compile(
    r"\b(?:ids?|identifiers?|skus?|serials?|versions?|"
    r"(?:account|apartment|booking|case|confirmation|customer|employee|flight|invoice|"
    r"model|order|part|phone|policy|reference|room|serial|ticket|tracking|zip) (?:numbers?|codes?)|"
    r"postal codes?|dates?)\b",
    re.I,
)
_TIME_CONTEXT = re.compile(
    r"\b(?:(?:arrival|clock|departure|end|local|opening|closing|start|check[ -]?in|check[ -]?out) times?|"
    r"times? of day|year of|(?:calendar|fiscal|model) years?)\b|^(?:times?|years?)$",
    re.I,
)


def top_skills_request(text):
    value = " ".join(text.lower().strip(" .!?").split())
    return bool(re.fullmatch(
        r"(?:(?:(?:can|could|would) you |please )?(?:show(?: me)?|list|what are) )?"
        r"(?:the |my |your |our )?(?:top|most used|most-used) (?:codex )?skills", value
    ))


@dataclass(frozen=True)
class Row:
    label: str
    detail: str
    group: str
    status: str


@dataclass(frozen=True)
class Card:
    title: str
    summary: str
    kind: str
    rows: tuple[Row, ...]
    catalog: str = ""

    @classmethod
    def from_panel(cls, data):
        title = data.get("title", "")
        summary = data.get("summary", "")
        catalog = data.get("catalog", "")
        rows = tuple(
            Row(*(str(row[key]) if row.get(key) is not None else ""
                  for key in ("label", "detail", "group", "status")))
            for row in data.get("rows", []) if isinstance(row, dict) and row.get("label")
        )
        if title and (summary or rows or catalog == "skills"):
            return cls(str(title), str(summary or ""), data.get("kind", "answer"), rows, catalog)
        return None


_STYLE = """
:root{color-scheme:dark;--ground:#100e0c;--tile:#1a1512;--tile2:#211b16;--line:#2a241d;
  --bone:#f1ebdf;--dim:#8a8073;--gold:#c9a96a}
*{box-sizing:border-box}
body{margin:0;background:var(--ground);color:var(--bone);
  font:500 clamp(16px,1.85vw,23px)/1.45 'Plus Jakarta Sans',-apple-system,BlinkMacSystemFont,sans-serif}
main{max-width:1240px;margin:auto;padding:clamp(22px,4vw,58px)}
header{display:grid;gap:.45rem;margin:0 0 clamp(19px,3vw,38px)}
h1,h2,h3,p{margin:0;overflow-wrap:anywhere}
h1{font-size:clamp(30px,4.3vw,62px);font-weight:800;letter-spacing:-.045em;line-height:1.07;text-transform:lowercase}
.summary{max-width:67ch;color:var(--bone);font-size:clamp(17px,2vw,25px)}
.answer{max-width:36ch;font-size:clamp(22px,3.2vw,46px);line-height:1.24}
.stats{display:flex;flex-wrap:wrap;gap:.35em 1.7em;margin-top:.2em}
.stats p{display:flex;align-items:baseline;gap:.35em}
.stats strong{color:var(--gold);font-size:clamp(24px,3.3vw,41px);font-variant-numeric:tabular-nums}
.grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,260px),1fr));gap:12px}
.card{min-width:0;padding:.75em .85em;background:var(--tile);border:1px solid var(--line);border-radius:5px}
.card h3{font-size:1.02em;font-weight:800;line-height:1.16}
.card p{margin-top:.35em;font-size:.92em}
.card small{display:block;margin-top:.32em;color:var(--gold);font-size:.76em}
.card small.disabled{color:var(--dim)}
.flow{display:grid;gap:10px;padding:0;margin:0;list-style:none;counter-reset:step}
.flow .card{display:grid;grid-template-columns:max-content minmax(0,1fr);align-items:start;gap:.72em}
.flow .card:before{counter-increment:step;content:counter(step);color:var(--gold);font-weight:800}
.groups{display:grid;gap:clamp(18px,3vw,35px)}
.skill-view{display:grid;align-items:start;gap:clamp(18px,3vw,35px)}
@media(min-width:780px){.skill-view:has(.provider-chart){grid-template-columns:minmax(0,2fr) minmax(0,3fr)}}
.provider-chart h2{font-size:.98em;margin-bottom:.55em}
.provider-chart .chart{gap:.65em;padding:.8em}
.provider-chart .chart-line{gap:.24em .7em}
.group h2{font-size:.95em;margin-bottom:.5em}
.group h2 span{margin-left:.5em;color:var(--gold);font-variant-numeric:tabular-nums}
.group .grid{grid-template-columns:repeat(auto-fit,minmax(min(100%,185px),1fr))}
.chart{display:grid;gap:1em;padding:clamp(12px,2vw,26px);margin:0 0 clamp(19px,3vw,38px);
  background:var(--tile);border:1px solid var(--line);border-radius:5px}
.chart:last-child{margin-bottom:0}
.chart-line{display:grid;grid-template-columns:minmax(0,1fr) minmax(0,max-content);gap:.36em .8em}
.chart-line strong,.chart-line span{font-variant-numeric:tabular-nums;overflow-wrap:anywhere}
.chart-line>span{color:var(--gold)}
.track{grid-column:1/-1;position:relative;height:12px;background:var(--tile2);border-radius:2px}
.bar,.zero{position:absolute;top:0;bottom:0;border-radius:2px}
.bar{background:var(--gold)}
.zero{width:1px;background:var(--bone);opacity:.65}
.axis{display:flex;justify-content:space-between;gap:1em;color:var(--bone);font-size:.74em}
"""


def _text(tag, value, cls=""):
    if not value:
        return ""
    attr = f' class="{cls}"' if cls else ""
    return f"<{tag}{attr}>{escape(value)}</{tag}>"


def _row_contents(row):
    return (_text("h3", row.label) + _text("p", row.detail)
            + _text("small", row.status, "disabled" if row.status == "Disabled" else ""))


def _rows(card):
    if card.kind == "checklist":
        body = "".join(f'<li class="card"><div>{_row_contents(row)}</div></li>' for row in card.rows)
        return f'<ol class="flow">{body}</ol>'
    body = "".join(f'<article class="card">{_row_contents(row)}</article>' for row in card.rows)
    return f'<div class="grid">{body}</div>'


def _quantity(detail):
    detail = detail.strip()
    accounting = detail.startswith("(") and detail.endswith(")")
    match = _NUMBER.fullmatch(detail[1:-1].strip() if accounting else detail)
    if not match or (match["currency"] and match["unit"]) or (match["sign"] and match["currency_sign"]):
        return None
    unit = match["currency"] or match["unit"] or ""
    if unit.casefold() in ("percent", "per cent"):
        unit = "%"
    sign = match["sign"] or match["currency_sign"]
    if (accounting and (not match["currency"] or sign)) or _TIME_OR_DATE_UNIT.fullmatch(unit) or _IDENTIFIER.search(unit):
        return None
    value = Decimal(match["value"].replace(",", ""))
    if accounting or sign in ("-", "−"):
        value = -value
    return value, unit


def _common_unit(units):
    if len(units) == 1:
        return next(iter(units))
    # Match ordinary noun plurals while keeping distinct unit symbols such as m and ms.
    for unit in sorted(units, key=len):
        if (len(unit) < 3 and unit not in {"ad", "hr"}) or not unit.islower():
            continue
        plurals = {unit, unit + "s", unit + "es"}
        if unit.endswith("y"):
            plurals.add(unit[:-1] + "ies")
        if units <= plurals:
            return unit
    return None


def _series(rows, title):
    if len(rows) < 2 or any(not label.strip() for label, _ in rows):
        return None
    numbers = [_quantity(detail) for _, detail in rows]
    if any(number is None for number in numbers):
        return None
    unit = _common_unit({unit for _, unit in numbers})
    headings = [title, *(label for label, _ in rows)]
    if unit is None or (not unit and any(
        _IDENTIFIER.search(heading) or _TIME_CONTEXT.search(heading) for heading in headings
    )):
        return None
    return [(label, detail, value) for (label, detail), (value, _) in zip(rows, numbers)], unit


def chart_data(card_dict):
    """Return a single compatible series from the card's displayed values."""
    if not isinstance(card_dict, dict) or card_dict.get("catalog") == "skills":
        return None
    rows = card_dict.get("rows")
    if not isinstance(rows, (list, tuple)):
        return None
    pairs = []
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("label"), str):
            return None
        detail = row.get("detail")
        if not isinstance(detail, (str, int, float)) or isinstance(detail, bool):
            return None
        if isinstance(detail, int) and abs(detail) >= 10 ** 15:
            return None
        pairs.append((row["label"], str(detail)))
    series = _series(pairs, str(card_dict.get("title") or ""))
    if series is None:
        return None
    measurements, unit = series
    points = []
    for label, detail, value in measurements:
        numeric = int(value) if value == value.to_integral_value() else float(value)
        if Decimal(str(numeric)) != value:
            return None
        points.append({"label": label, "detail": detail, "value": numeric})
    return {"points": points, "unit": unit}


def _chart(series):
    values = [value for _, _, value in series]
    low, high = min(0, *values), max(0, *values)
    span = high - low or Decimal(1)
    zero = -low / span * 100
    lines = []
    for label, detail, value in series:
        start = (min(value, 0) - low) / span * 100
        width = abs(value) / span * 100
        lines.append(f'<div class="chart-line">{_text("strong", label)}{_text("span", detail)}'
                     f'<div class="track"><span class="bar" style="left:{start:.6f}%;width:{width:.6f}%"></span>'
                     f'<span class="zero" style="left:{zero:.6f}%"></span></div></div>')
    axis = f'<div class="axis"><span>{low:g}</span><span>{high:g}</span></div>' if high != low else ""
    return f'<figure class="chart">{"".join(lines)}{axis}</figure>'


def _skills(card, show_chart):
    groups = {}
    for row in card.rows:
        groups.setdefault(row.group or "Unspecified provider", []).append(row)
    status = Counter(row.status for row in card.rows)
    stats = f"<p><strong>{len(card.rows)}</strong> {('skill' if len(card.rows) == 1 else 'skills')}</p>"
    if status["Enabled"]:
        stats += f'<p><strong>{status["Enabled"]}</strong> enabled</p>'
    if status["Disabled"]:
        stats += f'<p><strong>{status["Disabled"]}</strong> disabled</p>'
    header = f'<div class="stats">{stats}</div>'
    counts = sorted(groups.items(), key=lambda item: (-len(item[1]), item[0].casefold()))
    view = []
    if (show_chart and groups) or len(groups) > 1:
        series = [(group, f"{len(rows)}", Decimal(len(rows))) for group, rows in counts[:4]]
        if len(counts) > 4:
            remaining = sum(len(rows) for _, rows in counts[4:])
            series.append((f"Other providers ({len(counts) - 4})", str(remaining), Decimal(remaining)))
        view.append('<section class="provider-chart">' + _text("h2", "Skills by provider")
                    + _chart(series) + "</section>")
    sections = []
    for group, rows in counts:
        cells = "".join(f'<article class="card">{_row_contents(row)}</article>' for row in rows)
        sections.append(f'<section class="group"><h2>{escape(group)} <span>{len(rows)}</span></h2>'
                        f'<div class="grid">{cells}</div></section>')
    view.append(f'<div class="groups">{"".join(sections)}</div>')
    return header, f'<div class="skill-view">{"".join(view)}</div>'


def render(card, *, show_chart=False):
    # All words and numeric labels originate in the published panel. CSS is ours.
    title = _text("h1", card.title)
    summary = "" if card.summary == card.title else card.summary
    intro = _text("p", summary, "summary" if card.rows else "answer")
    if card.catalog == "skills":
        stats, body = _skills(card, show_chart)
        intro = stats + intro
    else:
        series = _series([(row.label, row.detail) for row in card.rows], card.title)
        body = _chart(series[0]) if series else _rows(card) if card.rows else ""
    return (f'<!doctype html><html lang="en"><style>{_STYLE}</style><body><main>'
            f'<header>{title}{intro}</header>{body}</main></body></html>')
