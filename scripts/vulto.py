"""
Vulto — o fantasminha que come as suas contribuições do GitHub.

Busca o calendário de contribuições pela API GraphQL do GitHub e gera um
SVG animado em que o Vulto percorre o gráfico comendo cada quadradinho.

Uso (na GitHub Action):
    GITHUB_TOKEN=... python scripts/vulto.py cibelelira assets/contrib/vulto.svg

Teste local sem token:
    python scripts/vulto.py --demo assets/contrib/vulto.svg
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request

# ---------- cores (mesmas do perfil) ----------
BG = "#110b17"
LINE = "#3a2b4a"
LILAC = "#b9a3e3"
MAUVE = "#d390ad"
BONE = "#f0e8f0"
MUTED = "#9a8cad"
SIL = "#07040a"
LEVELS = ["#241a30", "#4a3570", "#6e4fa3", "#9a7fd0", "#c9b6f0"]
EATEN = "#1c1427"
LEVEL_INDEX = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
MESES = ["jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"]
MONO = "ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# ---------- layout ----------
CELL, GAP = 13, 3
STEP = CELL + GAP
OX, OY = 56, 64
WIDTH = 960

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks { contributionDays { date weekday contributionCount contributionLevel } }
      }
    }
  }
}"""


def fetch(login, token):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json", "User-Agent": "vulto"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise SystemExit(f"Erro da API do GitHub: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = []
    for wk in cal["weeks"]:
        weeks.append([(d["date"], d["weekday"], d["contributionCount"], LEVEL_INDEX.get(d["contributionLevel"], 0))
                      for d in wk["contributionDays"]])
    return cal["totalContributions"], weeks


def demo():
    random.seed(7)
    start = dt.date.today() - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # domingo
    weeks, total = [], 0
    hot = {13, 14, 16, 18, 19, 23, 25, 30, 40, 42, 44, 46, 47, 48, 49, 50, 51, 52}
    for w in range(53):
        days = []
        for d in range(7):
            date = start + dt.timedelta(days=w * 7 + d)
            if date > dt.date.today():
                break
            lv = random.choice([1, 1, 1, 2, 2, 3, 4]) if (w in hot and random.random() < .38) else 0
            cnt = lv * 2
            total += cnt
            days.append((date.isoformat(), d, cnt, lv))
        weeks.append(days)
    return total, weeks


def ghost_shape():
    body = "M-44 16 C-44 -36 44 -36 44 16 L44 82 Q36 92 28 82 Q20 92 12 82 Q4 92 -4 82 Q-12 92 -20 82 Q-28 92 -36 82 L-44 84Z"
    return f"""<path d="{body}" fill="{BONE}"/>
<ellipse cx="-14" cy="14" rx="5" ry="7" fill="{SIL}"/><ellipse cx="14" cy="14" rx="5" ry="7" fill="{SIL}"/>
<circle cx="-12" cy="11" r="1.6" fill="#fff"/><circle cx="16" cy="11" r="1.6" fill="#fff"/>
<ellipse cx="-25" cy="28" rx="6" ry="3.5" fill="{MAUVE}" opacity=".4"/><ellipse cx="25" cy="28" rx="6" ry="3.5" fill="{MAUVE}" opacity=".4"/>
<path class="mouth" d="M-6 27 Q0 36 6 27Z" fill="{SIL}"/>"""


def build(total, weeks):
    cells, targets = [], []
    for w, days in enumerate(weeks):
        order = days if w % 2 == 0 else list(reversed(days))  # zigue-zague
        for date, wd, cnt, lv in order:
            x, y = OX + w * STEP, OY + wd * STEP
            i = len(cells)
            cells.append((x, y, lv))
            if lv > 0:
                targets.append((i, x + CELL / 2, y + CELL / 2))

    gy0 = OY + 3 * STEP + CELL / 2
    path = [(-60, gy0)] + [(cx, cy) for _, cx, cy in targets] + [(WIDTH + 60, gy0)]
    dist = [0.0]
    for (x1, y1), (x2, y2) in zip(path, path[1:]):
        dist.append(dist[-1] + math.hypot(x2 - x1, y2 - y1))
    D = dist[-1]
    move = max(14.0, D / 95)          # segundos andando
    T = move + 4                       # + pausa com tudo comido
    pct = lambda d: d / D * (move / T) * 100

    css, body = [], []
    # quadradinhos
    for i, (x, y, lv) in enumerate(cells):
        body.append(f'<rect id="c{i}" x="{x}" y="{y}" width="{CELL}" height="{CELL}" rx="3" fill="{LEVELS[lv]}"/>')
    # quando o Vulto chega em cada alvo
    for k, (i, cx, cy) in enumerate(targets):
        p = pct(dist[k + 1])
        a, b = p, min(p + 0.6, 99)
        css.append(f"#c{i}{{animation:e{k} {T:.2f}s linear infinite}}"
                   f"@keyframes e{k}{{0%,{a:.2f}%{{fill:{LEVELS[cells[i][2]]}}}{b:.2f}%,97%{{fill:{EATEN}}}100%{{fill:{LEVELS[cells[i][2]]}}}}}")
        body.append(f'<circle class="m{k}" cx="{cx}" cy="{cy}" r="1.6" fill="{LILAC}" opacity="0"/>')
        css.append(f".m{k}{{animation:m{k} {T:.2f}s linear infinite}}"
                   f"@keyframes m{k}{{0%,{a:.2f}%{{opacity:0}}{b:.2f}%,97%{{opacity:.55}}100%{{opacity:0}}}}")
        body.append(f'<path class="s{k}" transform="translate({cx} {cy})" d="M0 -7 L1.6 -1.6 L7 0 L1.6 1.6 L0 7 L-1.6 1.6 L-7 0 L-1.6 -1.6Z" fill="{MAUVE}" opacity="0"/>')
        css.append(f".s{k}{{animation:s{k} {T:.2f}s linear infinite}}"
                   f"@keyframes s{k}{{0%,{a:.2f}%{{opacity:0}}{b:.2f}%{{opacity:1}}{min(p + 4, 99.5):.2f}%,100%{{opacity:0}}}}")

    # trajeto do Vulto
    s = 0.3
    off = 27 * s
    frames = []
    for (x, y), d in zip(path, dist):
        frames.append(f"{pct(d):.3f}%{{transform:translate({x:.1f}px,{y - off:.1f}px)}}")
    frames.append(f"100%{{transform:translate({WIDTH + 60}px,{gy0 - off:.1f}px)}}")
    css.append(f".vulto{{animation:walk {T:.2f}s linear infinite}}@keyframes walk{{{''.join(frames)}}}")
    css.append(".bob{animation:bob 1.4s ease-in-out infinite}@keyframes bob{0%,100%{transform:translateY(0)}50%{transform:translateY(-4px)}}")
    css.append(".mouth{animation:chomp .35s steps(1) infinite;transform-box:fill-box;transform-origin:center}@keyframes chomp{50%{transform:scaleY(.3)}}")
    css.append("@media (prefers-reduced-motion: reduce){*{animation:none!important}}")

    # meses
    labels, last = [], None
    for w, days in enumerate(weeks):
        if not days:
            continue
        m = int(days[0][0][5:7])
        if m != last and w < len(weeks) - 2:
            labels.append(f'<text x="{OX + w * STEP}" y="{OY - 12}" font-family="{MONO}" font-size="11" fill="{MUTED}">{MESES[m - 1]}</text>')
            last = m
    week_lbl = "".join(f'<text x="{OX - 10}" y="{OY + d * STEP + 10}" font-family="{MONO}" font-size="10" fill="{MUTED}" text-anchor="end">{n}</text>'
                       for d, n in [(1, "seg"), (3, "qua"), (5, "sex")])

    H = OY + 7 * STEP + 56
    txt = f"{total} contribuições no último ano  ✦  o Vulto passa comendo todas"
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{WIDTH}" height="{H}" viewBox="0 0 {WIDTH} {H}" role="img" aria-label="Gráfico de contribuições: {total} no último ano, com o fantasminha Vulto comendo os quadradinhos.">
<style>{''.join(css)}</style>
<rect width="{WIDTH}" height="{H}" rx="16" fill="{BG}"/>
<radialGradient id="glow" cx="85%" cy="0%" r="55%"><stop offset="0" stop-color="#4b2f6b" stop-opacity=".45"/><stop offset="1" stop-color="{BG}" stop-opacity="0"/></radialGradient>
<rect width="{WIDTH}" height="{H}" rx="16" fill="url(#glow)"/>
{''.join(labels)}{week_lbl}
{''.join(body)}
<g class="vulto"><g class="bob"><g transform="scale({s})">{ghost_shape()}</g></g></g>
<text x="{OX}" y="{H - 22}" font-family="{MONO}" font-size="12" fill="{MUTED}" xml:space="preserve">{txt}</text>
<rect x=".5" y=".5" width="{WIDTH - 1}" height="{H - 1}" rx="16" fill="none" stroke="{LINE}"/>
</svg>"""


def main():
    args = sys.argv[1:]
    if args and args[0] == "--demo":
        total, weeks = demo()
        out = args[1] if len(args) > 1 else "vulto.svg"
    else:
        if len(args) < 2:
            raise SystemExit("uso: python scripts/vulto.py <usuario> <arquivo.svg>")
        token = os.environ.get("GITHUB_TOKEN")
        if not token:
            raise SystemExit("Defina GITHUB_TOKEN.")
        total, weeks = fetch(args[0], token)
        out = args[1]
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write(build(total, weeks))
    print(f"gerado {out} ({total} contribuições)")


if __name__ == "__main__":
    main()
