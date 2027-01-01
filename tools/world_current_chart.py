"""Draw assets/current-price-warnings.svg from docs/current-price-results/final.json. Needs only the standard library."""

import json
from pathlib import Path

INK, SOFT, GRID, BACK = "#191919", "#666666", "#e7e7e7", "#ffffff"
BAR, PLAIN = "#257de0", "#b5b5b5"
LEFT, WIDTH, SCALE, STEP, HEIGHT = 300, 900, 8.6, 62, 34


def rows(final):
    said, picked = final["warnings"], final["choices"]
    return [("Guess: how often it usually rises", "", said["usual rate"], PLAIN),
            ("Current system", "starts from the last published price", said["current"], PLAIN),
            ("Estimate today's price, then warn", "the idea tested here", said[picked["method"]], BAR),
            ("Retrained, no estimate", "same model, taught the new question", said[picked["retrained"]], PLAIN)]


def draw(final):
    lines, y = [], 118
    text = lambda x, y, s, size=15, fill=INK, weight=400, anchor="start": lines.append(
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" font-weight="{weight}" text-anchor="{anchor}">{s}</text>')
    table = rows(final)
    bottom = y + STEP * len(table)
    text(24, 38, "Estimating today's price did not make the warnings better than simple retraining", 19, INK, 600)
    text(24, 64, "Of every 100 warnings, how many were followed by a further rise of 10% or more in the next three months", 14, SOFT)
    rate = table[1][2]["share warned"]
    text(24, 84, f"Each method warned on about {rate:.1%} of forecasts after weighting, 2023 to 2026", 14, SOFT)
    for value in (0, 20, 40, 60):
        x = LEFT + value * SCALE
        lines.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{y - 8}" y2="{bottom - 12}" stroke="{GRID}"/>')
        text(f"{x:.1f}", bottom + 8, value, 13, SOFT, 400, "middle")
    usual = 100 * table[0][2]["usual share of rises"]
    for name, note, found, fill in table:
        value = 100 * found["right"]
        text(LEFT - 14, y + (15 if note else 22), name, 15, INK, 600 if fill == BAR else 400, "end")
        if note:
            text(LEFT - 14, y + 33, note, 12.5, SOFT, 400, "end")
        end = LEFT + value * SCALE
        lines.append(f'<path d="M{LEFT} {y}H{end - 4:.1f}q4 0 4 4v{HEIGHT - 8}q0 4 -4 4H{LEFT}z" fill="{fill}"/>')
        text(f"{end + 10:.1f}", y + 23, f"{value:.0f}", 17, INK, 600)
        y += STEP
    x = LEFT + usual * SCALE
    lines.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="110" y2="{bottom - 12}" stroke="{INK}" stroke-width="1.5" stroke-dasharray="2 4"/>')
    text(24, bottom + 38, f"Dotted line: a rise of 10% follows {usual:.0f} of every 100 forecasts, with or without a warning.", 13, SOFT)
    text(24, bottom + 58, "Source: World Food Programme prices, via the Humanitarian Data Exchange (CC BY 3.0 IGO). Our calculations.", 13, SOFT)
    height = bottom + 76
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {height}" font-family="system-ui, -apple-system, \'Segoe UI\', Arial, sans-serif" '
            f'role="img" aria-label="Bars of right warnings out of 100, by method">\n<rect width="{WIDTH}" height="{height}" fill="{BACK}"/>\n'
            + "\n".join(lines) + "\n</svg>\n")


if __name__ == "__main__":
    final = json.loads(Path("docs/current-price-results/final.json").read_text())
    Path("assets/current-price-warnings.svg").write_text(draw(final), encoding="utf-8")
