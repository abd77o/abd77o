#!/usr/bin/env python3
"""Fetch live public GitHub data for abd77o and regenerate dynamic profile SVGs.

Zero third-party dependencies (Python 3.10+ stdlib only).
Uses public, non-private repositories only so no private data is ever exposed.

Updates:
  - assets/stats-panel.svg
  - assets/contributions.svg
  - assets/project-devanvil.svg
  - assets/project-7disc.svg
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import math
import os
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_MONO = "'JetBrains Mono','Fira Code','SF Mono','Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"
DEFAULT_USER = "abd77o"

LANG_COLORS = [
    "#4dff9e",  # Tier 1: brightest matrix phosphor
    "#18d67a",  # Tier 2: emerald
    "#0f9656",  # Tier 3: deep emerald
    "#0d7545",  # Tier 4: pine
    "#205c41",  # Tier 5: other / muted jade
]


def esc(text: str) -> str:
    return escape(str(text), {'"': "&quot;", "'": "&apos;"})


def shared_defs(uid: str) -> str:
    return f"""
  <defs>
    <linearGradient id="{uid}-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#07120c"/>
      <stop offset="55%" stop-color="#050b08"/>
      <stop offset="100%" stop-color="#030806"/>
    </linearGradient>
    <radialGradient id="{uid}-glow-tl" cx="10%" cy="0%" r="58%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{uid}-glow-br" cx="95%" cy="100%" r="52%">
      <stop offset="0%" stop-color="#059669" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#059669" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="{uid}-border" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1f6b47"/>
      <stop offset="45%" stop-color="#0f3322"/>
      <stop offset="100%" stop-color="#195538"/>
    </linearGradient>
    <filter id="{uid}-bloom" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.2" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="{uid}-scan" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="1" fill="#4dff9e" fill-opacity="0.025"/>
    </pattern>
  </defs>"""


def corner_ticks(w: int, h: int, pad: int = 10, ln: int = 9, color: str = "#22c57e", op: float = 0.45) -> str:
    return (
        f'<g stroke="{color}" stroke-opacity="{op}" stroke-width="1.2" fill="none">'
        f'<path d="M{pad} {pad+ln} V{pad} H{pad+ln}"/>'
        f'<path d="M{w-pad-ln} {pad} H{w-pad} V{pad+ln}"/>'
        f'<path d="M{pad} {h-pad-ln} V{h-pad} H{pad+ln}"/>'
        f'<path d="M{w-pad-ln} {h-pad} H{w-pad} V{h-pad-ln}"/>'
        f"</g>"
    )


def panel_frame(uid: str, x: float, y: float, w: float, h: float, r: int = 14) -> str:
    return (
        f'<g transform="translate({x},{y})">'
        f'<rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="{r}" fill="url(#{uid}-bg)" stroke="url(#{uid}-border)" stroke-width="1.2"/>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-glow-tl)"/>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-glow-br)"/>'
        f'<rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-scan)"/>'
        f"{corner_ticks(int(w), int(h))}"
        f"</g>"
    )


def gh_get(url: str, token: str | None) -> Any:
    headers = {
        "User-Agent": "abd77o-profile-updater",
        "Accept": "application/vnd.github+json",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=25) as resp:
        return json.loads(resp.read().decode("utf-8"))


def fetch_public_snapshot(username: str, token: str | None) -> dict[str, Any]:
    today = dt.datetime.now(dt.timezone.utc).date()
    since_date = today - dt.timedelta(days=364)
    since_iso = f"{since_date.isoformat()}T00:00:00Z"

    user = gh_get(f"https://api.github.com/users/{username}", token)
    repos = gh_get(f"https://api.github.com/users/{username}/repos?per_page=100&type=owner", token)
    public_repos = [r for r in repos if not r.get("private")]
    original_repos = [r for r in public_repos if not r.get("fork")]

    lang_bytes: Counter[str] = Counter()
    day_counts: Counter[str] = Counter()
    total_commits = 0
    total_releases = 0
    total_stars = 0
    repo_meta: dict[str, dict[str, Any]] = {}

    for r in public_repos:
        cdate = (r.get("created_at") or "")[:10]
        if cdate and cdate >= since_date.isoformat():
            day_counts[cdate] += 1

    for r in original_repos:
        name = r["name"]
        stars = int(r.get("stargazers_count") or 0)
        forks = int(r.get("forks_count") or 0)
        total_stars += stars

        # Languages (skip empty/profile-only SVG repo from distorting code chart if desired)
        langs = gh_get(f"https://api.github.com/repos/{username}/{name}/languages", token)
        if name.lower() != username.lower():
            for lname, lbytes in langs.items():
                lang_bytes[lname] += int(lbytes)

        # Releases
        rels = gh_get(f"https://api.github.com/repos/{username}/{name}/releases?per_page=100", token)
        rel_count = len(rels)
        latest_tag = rels[0]["tag_name"] if rels else None
        total_releases += rel_count

        # Commits on default branch (skip automated profile bot commits!)
        repo_commits = 0
        for page in range(1, 11):
            try:
                cs = gh_get(
                    f"https://api.github.com/repos/{username}/{name}/commits?since={since_iso}&per_page=100&page={page}",
                    token,
                )
            except urllib.error.HTTPError as e:
                if e.code == 409:  # empty repo
                    cs = []
                else:
                    raise
            if not cs:
                break
            for c in cs:
                msg = (c.get("commit", {}).get("message") or "")
                author_login = (c.get("author") or {}).get("login") or ""
                if msg.startswith("chore(profile): auto-update") or author_login.endswith("[bot]"):
                    continue
                date_str = ((c.get("commit", {}).get("author") or {}).get("date") or "")[:10]
                if date_str:
                    day_counts[date_str] += 1
                repo_commits += 1
            if len(cs) < 100:
                break
        total_commits += repo_commits

        repo_meta[name] = {
            "name": name,
            "description": r.get("description") or "",
            "language": r.get("language") or "",
            "stars": stars,
            "forks": forks,
            "releases": rel_count,
            "latest_tag": latest_tag,
            "commits": repo_commits,
            "homepage": r.get("homepage") or "",
            "html_url": r.get("html_url") or f"https://github.com/{username}/{name}",
        }

    # Public PRs & Issues authored in the last 365 days
    try:
        pr_res = gh_get(
            f"https://api.github.com/search/issues?q=author:{username}+type:pr+is:public+created:>={since_date.isoformat()}&per_page=100",
            token,
        )
        total_prs = int(pr_res.get("total_count") or 0)
        for it in pr_res.get("items", []):
            d = (it.get("created_at") or "")[:10]
            if d:
                day_counts[d] += 1
    except Exception:
        total_prs = 0

    try:
        iss_res = gh_get(
            f"https://api.github.com/search/issues?q=author:{username}+type:issue+is:public+created:>={since_date.isoformat()}&per_page=100",
            token,
        )
        total_issues = int(iss_res.get("total_count") or 0)
        for it in iss_res.get("items", []):
            d = (it.get("created_at") or "")[:10]
            if d:
                day_counts[d] += 1
    except Exception:
        total_issues = 0

    # Aggregate top 4 languages + Other
    sorted_langs = sorted(lang_bytes.items(), key=lambda kv: -kv[1])
    total_bytes = sum(v for _, v in sorted_langs) or 1
    top_langs: list[dict[str, Any]] = []
    if len(sorted_langs) <= 5:
        for nm, sz in sorted_langs:
            top_langs.append({"name": nm, "bytes": sz, "pct": sz / total_bytes * 100.0})
    else:
        for nm, sz in sorted_langs[:4]:
            top_langs.append({"name": nm, "bytes": sz, "pct": sz / total_bytes * 100.0})
        other_bytes = sum(sz for _, sz in sorted_langs[4:])
        top_langs.append({"name": "Other", "bytes": other_bytes, "pct": other_bytes / total_bytes * 100.0})

    # Build 365-day array ending on `today`
    daily: list[dict[str, Any]] = []
    for i in range(365):
        day = since_date + dt.timedelta(days=i)
        ds = day.isoformat()
        daily.append({"date": ds, "count": int(day_counts.get(ds, 0))})

    return {
        "username": username,
        "updated_at": today.isoformat(),
        "followers": int(user.get("followers") or 0),
        "public_repos": len(public_repos),
        "original_repos": len(original_repos),
        "stats": {
            "commits": total_commits,
            "releases": total_releases,
            "repos": len(public_repos),
            "stars": total_stars,
            "issues": total_issues,
            "prs": total_prs,
        },
        "languages": top_langs,
        "daily": daily,
        "repos": repo_meta,
    }


def compute_streaks(daily: list[dict[str, Any]]) -> tuple[int, str, str, int, str, str, int, int]:
    total = sum(d["count"] for d in daily)
    active_days = sum(1 for d in daily if d["count"] > 0)

    longest = 0
    l_start = l_end = ""
    run = 0
    r_start = ""
    for d in daily:
        if d["count"] > 0:
            if run == 0:
                r_start = d["date"]
            run += 1
            if run >= longest:
                longest = run
                l_start = r_start
                l_end = d["date"]
        else:
            run = 0

    # Current streak (allow today == 0 if yesterday had activity)
    idx = len(daily) - 1
    if idx >= 0 and daily[idx]["count"] == 0:
        idx -= 1
    cur = 0
    c_end = daily[idx]["date"] if idx >= 0 and daily[idx]["count"] > 0 else ""
    c_start = c_end
    while idx >= 0 and daily[idx]["count"] > 0:
        cur += 1
        c_start = daily[idx]["date"]
        idx -= 1

    return total, l_start, l_end, longest, c_start, c_end, cur, active_days


def build_stats_panel(snap: dict[str, Any]) -> str:
    w, h = 900, 248
    lw, rw = 442, 442
    gap = 16
    s = snap["stats"]

    # 6 stacked LED bars with balanced visual scale (nonlinear sqrt so small metrics stay readable!)
    metrics = [
        ("COMMITS", int(s["commits"])),
        ("RELEASES", int(s["releases"])),
        ("REPOS", int(s["repos"])),
        ("STARS", int(s["stars"])),
        ("ISSUES", int(s["issues"])),
        ("PRS", int(s["prs"])),
    ]
    max_val = max((v for _, v in metrics), default=1) or 1
    max_blocks = 12
    bar_w = 34
    bx0 = 36
    bstep = 65
    base_y = 204
    bh = 7.5
    bgap = 3.2

    bar_svgs: list[str] = []
    for idx, (label, val) in enumerate(metrics):
        if val <= 0:
            lit = 0
        else:
            # Smooth power curve so 91 -> 12 bars, 15 -> 7 bars, 5 -> 5 bars, 4 -> 4 bars, 2 -> 3 bars
            ratio = math.pow(val / max_val, 0.42)
            lit = max(2, min(max_blocks, int(round(ratio * max_blocks))))
        x = bx0 + idx * bstep
        # Render unlit housing + lit LED blocks
        for b in range(max_blocks):
            by = base_y - (b + 1) * (bh + bgap)
            if b < lit:
                t = b / max(lit - 1, 1)
                if t > 0.72:
                    col = "#6bffb3"
                elif t > 0.35:
                    col = "#1be082"
                else:
                    col = "#0ea35c"
                bar_svgs.append(
                    f'<rect x="{x}" y="{by:.1f}" width="{bar_w}" height="{bh}" rx="2" fill="{col}" filter="url(#sp-bloom)"/>'
                )
            else:
                bar_svgs.append(
                    f'<rect x="{x}" y="{by:.1f}" width="{bar_w}" height="{bh}" rx="2" fill="#091d14"/>'
                )
        num_y = base_y - lit * (bh + bgap) - 9
        bar_svgs.append(
            f'<text x="{x + bar_w/2:.1f}" y="{num_y:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="14" font-weight="800" fill="#e6fff2">{val}</text>'
        )
        bar_svgs.append(
            f'<text x="{x + bar_w/2:.1f}" y="224" text-anchor="middle" font-family="{FONT_MONO}" font-size="9" font-weight="600" letter-spacing="0.6" fill="#6ca88a">{label}</text>'
        )

    # Right Panel: 10x10 LED waffle matrix for languages
    langs = snap["languages"][:5]
    # Allocate exactly 100 cells using largest-remainder rounding
    exact = [l["pct"] for l in langs]
    floors = [int(math.floor(p)) for p in exact]
    remainder = 100 - sum(floors)
    order = sorted(range(len(exact)), key=lambda i: -(exact[i] - floors[i]))
    for k in range(max(0, remainder)):
        floors[order[k % len(order)]] += 1
    cell_colors: list[str] = []
    for li, cnt in enumerate(floors):
        cell_colors.extend([LANG_COLORS[li % len(LANG_COLORS)]] * cnt)
    cell_colors = (cell_colors + ["#091d14"] * 100)[:100]

    wx0 = lw + gap + 26
    wy0 = 66
    cs = 12.8
    cg = 3.2
    waffle_svgs: list[str] = []
    for i, col in enumerate(cell_colors):
        r, c = divmod(i, 10)
        cx = wx0 + c * (cs + cg)
        cy = wy0 + r * (cs + cg)
        extra = ' filter="url(#sp-bloom)"' if col in ("#4dff9e",) else ""
        waffle_svgs.append(
            f'<rect x="{cx:.1f}" y="{cy:.1f}" width="{cs}" height="{cs}" rx="2.4" fill="{col}" fill-opacity="0.92"{extra}/>'
        )

    # Legend next to waffle grid
    lx0 = wx0 + 10 * (cs + cg) + 22
    ly0 = 80
    legend_svgs: list[str] = []
    for li, l in enumerate(langs):
        y = ly0 + li * 30
        col = LANG_COLORS[li % len(LANG_COLORS)]
        legend_svgs.append(
            f'<rect x="{lx0:.1f}" y="{y-9}" width="10" height="10" rx="2" fill="{col}"/>'
            f'<text x="{lx0+18:.1f}" y="{y}" font-family="{FONT_MONO}" font-size="11.6" font-weight="600" fill="#d9ffeb">{esc(l["name"])}</text>'
            f'<text x="{lw+gap+rw-24}" y="{y}" text-anchor="end" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" fill="#6ca88a">{l["pct"]:.1f}%</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Live GitHub stats and language breakdown for abd77o">
  {shared_defs("sp")}
  <defs>
    <style>
      @keyframes liveBlink {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .live-dot {{ animation: liveBlink 2.2s ease-in-out infinite; }}
    </style>
  </defs>

  {panel_frame("sp", 0, 0, lw, h, 14)}
  {panel_frame("sp", lw + gap, 0, rw, h, 14)}

  <!-- Left header -->
  <text x="22" y="32" font-family="{FONT_MONO}" font-size="11.6" font-weight="600" fill="#9de8c2">GitHub stats <tspan fill="#4d8568">· public repos</tspan></text>
  <rect x="{lw-74}" y="17" width="54" height="20" rx="10" fill="#071d12" stroke="#1f6b47" stroke-width="0.9"/>
  <circle class="live-dot" cx="{lw-63}" cy="27" r="2.6" fill="#4dff9e"/>
  <text x="{lw-55}" y="30.5" font-family="{FONT_MONO}" font-size="8.8" font-weight="700" letter-spacing="0.8" fill="#63ffae">LIVE</text>
  <line x1="20" y1="45" x2="{lw-20}" y2="45" stroke="#103221" stroke-width="1"/>
  {''.join(bar_svgs)}

  <!-- Right header -->
  <text x="{lw+gap+22}" y="32" font-family="{FONT_MONO}" font-size="11.6" font-weight="600" fill="#9de8c2">Languages <tspan fill="#4d8568">· by code size</tspan></text>
  <rect x="{w-74}" y="17" width="54" height="20" rx="10" fill="#071d12" stroke="#1f6b47" stroke-width="0.9"/>
  <circle class="live-dot" cx="{w-63}" cy="27" r="2.6" fill="#4dff9e"/>
  <text x="{w-55}" y="30.5" font-family="{FONT_MONO}" font-size="8.8" font-weight="700" letter-spacing="0.8" fill="#63ffae">LIVE</text>
  <line x1="{lw+gap+20}" y1="45" x2="{w-20}" y2="45" stroke="#103221" stroke-width="1"/>
  {''.join(waffle_svgs)}
  {''.join(legend_svgs)}
</svg>
"""


def build_contributions(snap: dict[str, Any]) -> str:
    w, h = 900, 224
    daily = snap["daily"]
    total, l_start, l_end, longest, c_start, c_end, cur, active_days = compute_streaks(daily)

    # Align grid into Sunday..Saturday columns (53 weeks max)
    first_dt = dt.date.fromisoformat(daily[0]["date"])
    # Python weekday(): Mon=0..Sun=6 -> GitHub row: Sun=0..Sat=6
    lead_pad = (first_dt.weekday() + 1) % 7
    padded: list[dict[str, Any] | None] = [None] * lead_pad + daily
    n_weeks = math.ceil(len(padded) / 7)
    padded.extend([None] * (n_weeks * 7 - len(padded)))

    gx0 = 44
    gy0 = 76
    cell = 9.8
    gap = 2.6
    step = cell + gap

    # Determine adaptive intensity thresholds from non-zero days
    nz = sorted(d["count"] for d in daily if d["count"] > 0)
    def level(cnt: int) -> int:
        if cnt <= 0:
            return 0
        if not nz:
            return 1
        if cnt >= max(20, nz[int(len(nz) * 0.85)]):
            return 4
        if cnt >= max(10, nz[int(len(nz) * 0.55)]):
            return 3
        if cnt >= max(4, nz[int(len(nz) * 0.25)]):
            return 2
        return 1

    palette = {
        0: "#0a1c13",
        1: "#0c5232",
        2: "#108f54",
        3: "#1ad179",
        4: "#52ffa4",
    }

    cells_svg: list[str] = []
    month_labels: list[str] = []
    seen_months: set[tuple[int, int]] = set()
    for wk in range(n_weeks):
        x = gx0 + wk * step
        # Track month header on first real day of a new month
        for row in range(7):
            item = padded[wk * 7 + row]
            if item is not None:
                d_obj = dt.date.fromisoformat(item["date"])
                mk = (d_obj.year, d_obj.month)
                if mk not in seen_months and d_obj.day <= 7:
                    seen_months.add(mk)
                    month_labels.append(
                        f'<text x="{x:.1f}" y="67" font-family="{FONT_MONO}" font-size="9.4" fill="#528c70">{d_obj.strftime("%b")}</text>'
                    )
                break
        for row in range(7):
            item = padded[wk * 7 + row]
            if item is None:
                continue
            y = gy0 + row * step
            lv = level(item["count"])
            col = palette[lv]
            extra = ""
            if lv == 4:
                extra = f' class="hot-cell" style="animation-delay:{(wk%10)*0.28:.2f}s" filter="url(#ct-bloom)"'
            elif lv == 3:
                extra = f' filter="url(#ct-bloom)"'
            cells_svg.append(
                f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell}" height="{cell}" rx="2.2" fill="{col}"{extra}/>'
            )

    day_labels = [(1, "Mon"), (3, "Wed"), (5, "Fri")]
    dl_svgs = [
        f'<text x="36" y="{gy0 + r*step + 8:.1f}" text-anchor="end" font-family="{FONT_MONO}" font-size="8.9" fill="#528c70">{lbl}</text>'
        for r, lbl in day_labels
    ]

    # Legend
    leg_x = gx0
    leg_y = gy0 + 7 * step + 18
    legend_rects = [
        f'<rect x="{leg_x + 34 + i*13}" y="{leg_y-8}" width="9.5" height="9.5" rx="2" fill="{palette[i]}"/>'
        for i in range(5)
    ]

    # Right summary column
    sx = 724
    l_range = f"{l_start[5:]} → {l_end[5:]}" if longest > 0 else "no activity"
    c_range = f"{c_start[5:]} → {c_end[5:]}" if cur > 0 else f"as of {snap['updated_at']}"

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="52-week contribution heatmap for abd77o">
  {shared_defs("ct")}
  <defs>
    <style>
      @keyframes ctPulse {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.72; }}
      }}
      @keyframes ctDot {{
        0%, 100% {{ opacity: 1; }}
        50% {{ opacity: 0.35; }}
      }}
      .hot-cell {{ animation: ctPulse 4.6s ease-in-out infinite; }}
      .ct-live {{ animation: ctDot 2.2s ease-in-out infinite; }}
    </style>
  </defs>

  {panel_frame("ct", 0, 0, w, h, 14)}

  <!-- Header -->
  <text x="24" y="33" font-family="{FONT_MONO}" font-size="11.8" font-weight="600" fill="#9de8c2">Contributions <tspan fill="#4d8568">· last 12 months (public)</tspan></text>
  <rect x="736" y="17" width="142" height="22" rx="11" fill="#071d12" stroke="#1f6b47" stroke-width="0.9"/>
  <circle class="ct-live" cx="749" cy="28" r="2.6" fill="#4dff9e"/>
  <text x="758" y="31.5" font-family="{FONT_MONO}" font-size="8.8" font-weight="700" letter-spacing="0.7" fill="#63ffae">LIVE · AUTO-SYNCED</text>
  <line x1="20" y1="47" x2="880" y2="47" stroke="#103221" stroke-width="1"/>

  {''.join(month_labels)}
  {''.join(dl_svgs)}
  {''.join(cells_svg)}

  <!-- Legend -->
  <text x="{leg_x}" y="{leg_y}" font-family="{FONT_MONO}" font-size="9.2" fill="#528c70">Less</text>
  {''.join(legend_rects)}
  <text x="{leg_x + 104}" y="{leg_y}" font-family="{FONT_MONO}" font-size="9.2" fill="#528c70">More</text>
  <text x="698" y="{leg_y}" text-anchor="end" font-family="{FONT_MONO}" font-size="9.2" fill="#3f6e56">Updated {esc(snap["updated_at"])}</text>

  <!-- Vertical divider -->
  <line x1="712" y1="60" x2="712" y2="204" stroke="#103221" stroke-width="1"/>

  <!-- Summary Stats -->
  <text x="{sx}" y="70" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" letter-spacing="0.9" fill="#528c70">PUBLIC CONTRIBUTIONS</text>
  <text x="{sx}" y="96" font-family="{FONT_MONO}" font-size="24" font-weight="800" fill="#4dff9e" filter="url(#ct-bloom)">{total}</text>
  <text x="{sx}" y="110" font-family="{FONT_MONO}" font-size="9.2" fill="#5f997b">{active_days} active days in past year</text>

  <text x="{sx}" y="133" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" letter-spacing="0.9" fill="#528c70">LONGEST STREAK</text>
  <text x="{sx}" y="154" font-family="{FONT_MONO}" font-size="18" font-weight="700" fill="#e6fff2">{longest} <tspan font-size="11.5" font-weight="500" fill="#88c9a8">day{"s" if longest != 1 else ""}</tspan></text>
  <text x="{sx}" y="167" font-family="{FONT_MONO}" font-size="9" fill="#5f997b">{esc(l_range)}</text>

  <text x="{sx}" y="190" font-family="{FONT_MONO}" font-size="8.8" font-weight="600" letter-spacing="0.9" fill="#528c70">CURRENT STREAK</text>
  <text x="{sx+154}" y="190" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="#7ff2b5">{cur}d</text>
  <text x="{sx}" y="203" font-family="{FONT_MONO}" font-size="8.8" fill="#528c70">{esc(c_range)}</text>
</svg>
"""


def build_project_card(
    uid: str,
    title: str,
    tag: str,
    line1: str,
    line2: str,
    bullet_tags: list[str],
    lang_label: str,
    lang_color: str,
    stars: int,
    releases: int,
    cta: str,
) -> str:
    w, h = 442, 186
    tx = 22
    pills_svg: list[str] = []
    px = tx
    for b in bullet_tags:
        pw = len(b) * 6.4 + 18
        pills_svg.append(
            f'<rect x="{px:.1f}" y="116" width="{pw:.1f}" height="21" rx="5" fill="#071b11" stroke="#164a30" stroke-width="0.9"/>'
            f'<text x="{px + pw/2:.1f}" y="130" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.5" font-weight="600" fill="#8ce5b7">{esc(b)}</text>'
        )
        px += pw + 7

    tag_w = len(tag) * 6.6 + 18
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="{esc(title)} — {esc(line1)} {esc(line2)}">
  {shared_defs(uid)}
  {panel_frame(uid, 0, 0, w, h, 14)}
  <!-- Top emerald accent line -->
  <rect x="28" y="0.8" width="116" height="2" rx="1" fill="#4dff9e" fill-opacity="0.72"/>

  <!-- Header -->
  <text x="22" y="38" font-family="{FONT_MONO}" font-size="16.5" font-weight="800" fill="#ebfff4">{esc(title)}</text>
  <rect x="{w - 22 - tag_w:.1f}" y="21" width="{tag_w:.1f}" height="22" rx="11" fill="#082114" stroke="#1f6d47" stroke-width="0.9"/>
  <text x="{w - 22 - tag_w/2:.1f}" y="35.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.8" font-weight="700" fill="#4dff9e">{esc(tag)}</text>

  <!-- Subtitle -->
  <text x="22" y="69" font-family="{FONT_MONO}" font-size="11.2" fill="#a8e3c4">{esc(line1)}</text>
  <text x="22" y="88" font-family="{FONT_MONO}" font-size="11.2" fill="#77b394">{esc(line2)}</text>

  <!-- Tags -->
  {''.join(pills_svg)}

  <!-- Divider & Footer Meta -->
  <line x1="20" y1="149" x2="{w-20}" y2="149" stroke="#103221" stroke-width="1"/>
  <circle cx="28" cy="167" r="4" fill="{lang_color}"/>
  <text x="38" y="170.5" font-family="{FONT_MONO}" font-size="10.4" font-weight="600" fill="#b9ebd0">{esc(lang_label)}</text>

  <text x="148" y="170.5" font-family="{FONT_MONO}" font-size="10.4" fill="#7ff2b5">★ {stars}</text>
  <text x="200" y="170.5" font-family="{FONT_MONO}" font-size="10.4" fill="#6ca88a">{releases} releases</text>

  <text x="{w-22}" y="170.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" font-weight="700" fill="#4dff9e">{esc(cta)} ↗</text>
</svg>
"""


def render_all(snap: dict[str, Any]) -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    repos = snap.get("repos", {})

    da = repos.get("devanvil", {})
    da_card = build_project_card(
        uid="pda",
        title="devanvil",
        tag=da.get("latest_tag") or "v2.2.0",
        line1="Zero-dependency offline Developer Studio, 16-tool",
        line2="AI Agent MCP Server & CLI — 18 studios in ~200 KB.",
        bullet_tags=["0 DEPS", "MCP SERVER", "OPENAPI", "SARIF", "NPM + BREW"],
        lang_label="TypeScript",
        lang_color="#3178c6",
        stars=int(da.get("stars", 2)),
        releases=int(da.get("releases", 12)),
        cta="Open repo",
    )

    ds = repos.get("7DiscImageStudio", {})
    ds_card = build_project_card(
        uid="pds",
        title="7DiscImageStudio",
        tag=ds.get("latest_tag") or "v0.2.1",
        line1="Burn pictures directly onto the data side of CD-Rs",
        line2="using your drive's laser — raw DAO, 638 KB binary.",
        bullet_tags=["WIN32", "IMGUI", "SCSI/MMC", "POLAR DITHER", "0 DEPS"],
        lang_label="C++",
        lang_color="#f34b7d",
        stars=int(ds.get("stars", 3)),
        releases=int(ds.get("releases", 3)),
        cta="Open repo",
    )

    outputs = {
        "stats-panel.svg": build_stats_panel(snap),
        "contributions.svg": build_contributions(snap),
        "project-devanvil.svg": da_card,
        "project-7disc.svg": ds_card,
    }
    for name, svg in outputs.items():
        p = ASSETS / name
        p.write_text(svg, encoding="utf-8")
        print(f"Wrote {p} ({len(svg.encode('utf-8')):,} bytes)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--user", default=os.environ.get("GH_PROFILE_USER", DEFAULT_USER))
    parser.add_argument("--from-snapshot", type=Path, default=None)
    parser.add_argument("--save-snapshot", type=Path, default=None)
    args = parser.parse_args()

    if args.from_snapshot:
        snap = json.loads(args.from_snapshot.read_text(encoding="utf-8"))
    else:
        token = os.environ.get("GH_STATS_TOKEN") or os.environ.get("GITHUB_TOKEN") or None
        snap = fetch_public_snapshot(args.user, token)
        if args.save_snapshot:
            args.save_snapshot.write_text(json.dumps(snap, indent=2), encoding="utf-8")

    render_all(snap)


if __name__ == "__main__":
    main()
