"""Draws assets/skyline.svg from the last year of public GitHub contributions."""
import datetime as dt
import json
import os
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
G = json.load(open(os.path.join(HERE, "glyphs.json")))
USER = "Dhanujaya738"


def text(s, font, size, x, y, color, anchor="s"):
    k = size / 100
    width = sum(G[font][c][1] for c in s) * k
    x -= {"s": 0, "m": width / 2, "e": width}[anchor]
    out = []
    for c in s:
        d, adv = G[font][c]
        if d:
            out.append(f'<path transform="translate({x:.1f} {y}) scale({k:.3f})" d="{d}"/>')
        x += adv * k
    return f'<g fill="{color}">{"".join(out)}</g>'


def fetch():
    q = "query($u:String!){user(login:$u){contributionsCollection{contributionCalendar{weeks{contributionDays{date contributionCount}}}}}}"
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        {"Authorization": "Bearer " + os.environ["GITHUB_TOKEN"], "User-Agent": USER},
    )
    data = json.load(urllib.request.urlopen(req, timeout=30))
    weeks = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]["weeks"]
    return {d["date"]: d["contributionCount"] for w in weeks for d in w["contributionDays"]}


def draw(days):
    dates = sorted(days)
    first = dt.date.fromisoformat(dates[0])
    start = first - dt.timedelta(days=(first.weekday() + 1) % 7)
    top = max(max(days.values()), 1)
    ux, uy, vx, vy = 17.6, 4.5, -11.6, 8.6
    ox, oy = 150, 158
    pt = lambda w, d, h=0: (ox + w * ux + d * vx, oy + w * uy + d * vy - h)
    poly = lambda ps, c: f'<path fill="{c}" d="M{" ".join(f"{a:.1f} {b:.1f}" for a, b in ps)}Z"/>'
    ramp = [("#3f86ff", "#2257c4", "#173f96"), ("#35c6ea", "#168db0", "#0f6884"), ("#ffd06a", "#d99a2b", "#a87118"), ("#ff7a5c", "#d64a3a", "#a5322b")]
    tiles, bars, months, seen = [], [], [], set()
    g = 0.12
    for iso in dates:
        day, n = dt.date.fromisoformat(iso), days[iso]
        w, d = divmod((day - start).days, 7)
        a, b, c, e = (w + g, d + g), (w + 1 - g, d + g), (w + 1 - g, d + 1 - g), (w + g, d + 1 - g)
        if day.day <= 7 and d == 0 and day.month not in seen and w < 52:
            seen.add(day.month)
            x, y = pt(w, 7.0)
            months.append(text(day.strftime("%b"), "f5", 17, x - 4, round(y + 24, 1), "#8fa8d8"))
        if not n:
            tiles.append(poly([pt(*p) for p in (a, b, c, e)], "#22346f"))
            continue
        h = 10 + 128 * (n / top) ** 0.62
        t, l, r = ramp[min(3, int(3.999 * (n / top) ** 0.62))]
        body = poly([pt(*e, h), pt(*c, h), pt(*c), pt(*e)], l) + poly([pt(*c, h), pt(*b, h), pt(*b), pt(*c)], r) + poly([pt(*p, h) for p in (a, b, c, e)], t)
        bars.append((w + d * 0.01, w, f'<g class="b" style="animation-delay:{w * 0.035:.2f}s">{body}</g>'))
    bars.sort(key=lambda z: z[0])
    total, active = sum(days.values()), sum(1 for v in days.values() if v)
    best = max(dates, key=lambda i: days[i])
    bd = dt.date.fromisoformat(best)
    info = (
        text("My year on GitHub", "br", 50, 52, 84, "#ffffff")
        + text(str(total), "br", 84, 1148, 98, "#ffffff", "e")
        + text("contributions in the last year", "f5", 23, 1148, 132, "#c3d0f5", "e")
        + text(f"{active} active days", "f7", 23, 52, 408, "#ffd27a")
        + text(f"Best day: {days[best]} on {bd.day} {bd.strftime('%B')}", "f7", 23, 52, 442, "#ff9a7c")
    )
    css = ".b{transform-box:fill-box;transform-origin:bottom;animation:g .9s cubic-bezier(.2,1.3,.4,1) backwards}@keyframes g{from{transform:scaleY(0)}}@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
    label = f"{total} GitHub contributions in the last year, {active} active days"
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1200 490" width="1200" height="490" role="img" aria-label="{label}"><style>{css}</style>'
        f'<defs><radialGradient id="g" cx=".62" cy="1.05" r=".85"><stop offset="0" stop-color="#2f55d8"/><stop offset=".5" stop-color="#16245e"/><stop offset="1" stop-color="#090b14"/></radialGradient></defs><rect width="1200" height="490" rx="32" fill="url(#g)"/>{"".join(tiles)}{"".join(z[2] for z in bars)}{"".join(months)}{info}</svg>'
    )


if __name__ == "__main__":
    days = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else fetch()
    out = os.path.join(HERE, "..", "assets", "skyline.svg")
    open(out, "w", encoding="utf-8").write(draw(days))
