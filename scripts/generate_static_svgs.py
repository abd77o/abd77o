#!/usr/bin/env python3
"""Generate static brand SVGs for abd77o's GitHub Profile README.

Zero external assets, zero scripts, 100% GitHub Camo compatible.
Produces:
  - assets/hero.svg
  - assets/git-log.svg
  - assets/tech-stack.svg
  - assets/cli-strip.svg
  - assets/footer.svg
"""

from __future__ import annotations

import base64
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "assets"
FONT_MONO = "'JetBrains Mono','Fira Code','SF Mono','Cascadia Code',ui-monospace,SFMono-Regular,Menlo,Consolas,monospace"

# Crisp 5x7 dot-matrix bitmap font for LED hero display
FONT_5X7: dict[str, list[str]] = {
    "A": ["01110", "10001", "10001", "11111", "10001", "10001", "10001"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "D": ["11100", "10010", "10001", "10001", "10001", "10010", "11100"],
    "L": ["10000", "10000", "10000", "10000", "10000", "10000", "11111"],
    "M": ["10001", "11011", "10101", "10101", "10001", "10001", "10001"],
    "O": ["01110", "10001", "10001", "10001", "10001", "10001", "01110"],
    "S": ["01111", "10000", "10000", "01110", "00001", "00001", "11110"],
    " ": ["00", "00", "00", "00", "00", "00", "00"],
}


def esc(text: str) -> str:
    return escape(text, {'"': "&quot;", "'": "&apos;"})


def shared_defs(uid: str) -> str:
    return f"""
  <defs>
    <linearGradient id="{uid}-bg" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#07120c"/>
      <stop offset="55%" stop-color="#050b08"/>
      <stop offset="100%" stop-color="#030806"/>
    </linearGradient>
    <radialGradient id="{uid}-glow-tl" cx="12%" cy="0%" r="55%">
      <stop offset="0%" stop-color="#10b981" stop-opacity="0.16"/>
      <stop offset="100%" stop-color="#10b981" stop-opacity="0"/>
    </radialGradient>
    <radialGradient id="{uid}-glow-br" cx="95%" cy="100%" r="50%">
      <stop offset="0%" stop-color="#059669" stop-opacity="0.12"/>
      <stop offset="100%" stop-color="#059669" stop-opacity="0"/>
    </radialGradient>
    <linearGradient id="{uid}-border" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#1f6b47"/>
      <stop offset="45%" stop-color="#0f3322"/>
      <stop offset="100%" stop-color="#195538"/>
    </linearGradient>
    <filter id="{uid}-bloom" x="-50%" y="-50%" width="200%" height="200%">
      <feGaussianBlur stdDeviation="2.4" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <filter id="{uid}-softglow" x="-60%" y="-60%" width="220%" height="220%">
      <feGaussianBlur stdDeviation="3.8" result="b"/>
      <feMerge>
        <feMergeNode in="b"/>
        <feMergeNode in="SourceGraphic"/>
      </feMerge>
    </filter>
    <pattern id="{uid}-scan" width="4" height="4" patternUnits="userSpaceOnUse">
      <rect width="4" height="1" fill="#4dff9e" fill-opacity="0.028"/>
    </pattern>
  </defs>"""


def corner_ticks(w: int, h: int, pad: int = 10, ln: int = 10, color: str = "#22c57e", op: float = 0.48) -> str:
    return (
        f'<g stroke="{color}" stroke-opacity="{op}" stroke-width="1.2" fill="none">'
        f'<path d="M{pad} {pad+ln} V{pad} H{pad+ln}"/>'
        f'<path d="M{w-pad-ln} {pad} H{w-pad} V{pad+ln}"/>'
        f'<path d="M{pad} {h-pad-ln} V{h-pad} H{pad+ln}"/>'
        f'<path d="M{w-pad-ln} {h-pad} H{w-pad} V{h-pad-ln}"/>'
        f"</g>"
    )


def card_bg(uid: str, w: int, h: int, r: int = 14) -> str:
    return f"""
  <rect x="0.75" y="0.75" width="{w-1.5}" height="{h-1.5}" rx="{r}" fill="url(#{uid}-bg)" stroke="url(#{uid}-border)" stroke-width="1.2"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-glow-tl)"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-glow-br)"/>
  <rect x="1" y="1" width="{w-2}" height="{h-2}" rx="{r}" fill="url(#{uid}-scan)"/>
  {corner_ticks(w, h)}"""


def build_hero(portrait_jpg_path: Path) -> str:
    w, h = 900, 294
    img_b64 = base64.b64encode(portrait_jpg_path.read_bytes()).decode("ascii")

    # Render recessed 64 x 9 LED signboard with "ABDO SALAMA"
    text = "ABDO SALAMA"
    cols_list: list[list[int]] = [[] for _ in range(7)]
    for idx, ch in enumerate(text):
        glyph = FONT_5X7[ch]
        for r in range(7):
            cols_list[r].extend(int(c) for c in glyph[r])
            if idx < len(text) - 1 and ch != " " and text[idx + 1] != " ":
                cols_list[r].append(0)
            elif idx < len(text) - 1:
                cols_list[r].append(0)

    n_cols = len(cols_list[0])
    # Center text inside a slightly wider matrix board
    board_cols = 64
    board_rows = 9
    col_off = (board_cols - n_cols) // 2
    row_off = 1

    bx, by = 294, 70
    bw, bh = 582, 86
    cell_x = (bw - 18) / board_cols
    cell_y = (bh - 14) / board_rows
    dot_s = min(cell_x, cell_y) * 0.78
    ox0 = bx + 9 + (cell_x - dot_s) * 0.5
    oy0 = by + 7 + (cell_y - dot_s) * 0.5

    off_dots: list[str] = []
    on_dots_glow: list[str] = []
    on_dots_core: list[str] = []
    for r in range(board_rows):
        for c in range(board_cols):
            dx = ox0 + c * cell_x
            dy = oy0 + r * cell_y
            is_on = (
                row_off <= r < row_off + 7
                and col_off <= c < col_off + n_cols
                and cols_list[r - row_off][c - col_off] == 1
            )
            if is_on:
                # Subtle phosphor wave delay across letters
                phase = (c / max(board_cols - 1, 1)) * 2.2
                # Vertical phosphor gradient (brighter top, rich emerald bottom)
                row_t = (r - row_off) / 6.0
                if row_t < 0.35:
                    fill = "#7effbd"
                elif row_t < 0.7:
                    fill = "#2cf28e"
                else:
                    fill = "#10c972"
                on_dots_glow.append(
                    f'<rect class="led-on" style="animation-delay:{phase:.2f}s" '
                    f'x="{dx:.1f}" y="{dy:.1f}" width="{dot_s:.1f}" height="{dot_s:.1f}" rx="1.4" fill="{fill}"/>'
                )
                on_dots_core.append(
                    f'<rect x="{dx+dot_s*0.24:.1f}" y="{dy+dot_s*0.22:.1f}" '
                    f'width="{dot_s*0.52:.1f}" height="{dot_s*0.36:.1f}" rx="0.8" fill="#d8ffea" fill-opacity="0.72"/>'
                )
            else:
                off_dots.append(
                    f'<rect x="{dx:.1f}" y="{dy:.1f}" width="{dot_s:.1f}" height="{dot_s:.1f}" rx="1.4" fill="#0b2016"/>'
                )

    pills = [
        ("15 RELEASES", "#10b981"),
        ("0 RUNTIME DEPS", "#22c57e"),
        ("MCP & CLI", "#14b8a6"),
        ("EN / AR", "#34d399"),
    ]
    pill_svgs: list[str] = []
    px = 294
    for lbl, dotc in pills:
        pw = len(lbl) * 6.9 + 30
        pill_svgs.append(
            f'<g transform="translate({px}, 238)">'
            f'<rect width="{pw:.1f}" height="24" rx="12" fill="#07160f" stroke="#184731" stroke-width="1"/>'
            f'<circle cx="12" cy="12" r="2.8" fill="{dotc}"/>'
            f'<text x="20" y="15.8" font-family="{FONT_MONO}" font-size="10" font-weight="600" letter-spacing="0.6" fill="#9de8c2">{esc(lbl)}</text>'
            f"</g>"
        )
        px += pw + 8

    return f"""<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Abdo Salama — Systems and Developer Tools Engineer">
  {shared_defs("hero")}
  <defs>
    <clipPath id="hero-pclip">
      <rect x="20" y="20" width="254" height="254" rx="12"/>
    </clipPath>
    <linearGradient id="hero-sweep" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#4dff9e" stop-opacity="0"/>
      <stop offset="50%" stop-color="#4dff9e" stop-opacity="0.10"/>
      <stop offset="100%" stop-color="#4dff9e" stop-opacity="0"/>
    </linearGradient>
    <linearGradient id="hero-sign-bg" x1="0%" y1="0%" x2="0%" y2="100%">
      <stop offset="0%" stop-color="#030a06"/>
      <stop offset="100%" stop-color="#05100a"/>
    </linearGradient>
    <style>
      @keyframes pulseDot {{
        0%, 100% {{ opacity: 1; transform: scale(1); }}
        50% {{ opacity: 0.42; transform: scale(0.86); }}
      }}
      @keyframes ledWave {{
        0%, 100% {{ opacity: 0.96; }}
        50% {{ opacity: 0.72; }}
      }}
      @keyframes scanMove {{
        0% {{ transform: translateY(-48px); }}
        100% {{ transform: translateY(270px); }}
      }}
      @keyframes blinkCur {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      .online-dot {{ transform-origin: 306px 40px; animation: pulseDot 2.4s ease-in-out infinite; }}
      .led-on {{ animation: ledWave 4.2s ease-in-out infinite; }}
      .scanline {{ animation: scanMove 6.5s linear infinite; }}
      .cursor {{ animation: blinkCur 1.1s steps(1) infinite; }}
    </style>
  </defs>

  {card_bg("hero", w, h, 16)}

  <!-- Left Matrix Portrait Bay -->
  <rect x="19" y="19" width="256" height="256" rx="13" fill="#020705" stroke="#1e6141" stroke-width="1.2"/>
  <g clip-path="url(#hero-pclip)">
    <image x="20" y="20" width="254" height="254" preserveAspectRatio="xMidYMid slice" href="data:image/jpeg;base64,{img_b64}"/>
    <!-- Animated soft phosphor scanline -->
    <rect class="scanline" x="20" y="20" width="254" height="36" fill="url(#hero-sweep)"/>
    <!-- Subtle inner vignette -->
    <rect x="20" y="20" width="254" height="254" fill="none" stroke="#020805" stroke-width="10" stroke-opacity="0.45"/>
    <!-- Subtle HUD reticles inside portrait -->
    <g stroke="#4dff9e" stroke-opacity="0.55" stroke-width="1.1" fill="none">
      <path d="M30 44 V30 H44"/>
      <path d="M250 30 H264 V44"/>
      <path d="M30 250 V264 H44"/>
      <path d="M250 264 H264 V250"/>
    </g>
    <rect x="30" y="242" width="76" height="16" rx="4" fill="#030d08" fill-opacity="0.78" stroke="#1c5c3d" stroke-width="0.8"/>
    <circle cx="39" cy="250" r="2.3" fill="#4dff9e"/>
    <text x="46" y="253.3" font-family="{FONT_MONO}" font-size="8.4" font-weight="600" letter-spacing="0.8" fill="#8ff7c0">NODE_01</text>
  </g>

  <!-- Right Column Top HUD Bar -->
  <rect x="294" y="27" width="84" height="26" rx="13" fill="#071910" stroke="#1a5c3b" stroke-width="1"/>
  <circle class="online-dot" cx="306" cy="40" r="3.6" fill="#4dff9e" filter="url(#hero-bloom)"/>
  <text x="316" y="43.5" font-family="{FONT_MONO}" font-size="10.2" font-weight="700" letter-spacing="1.1" fill="#63ffae">ONLINE</text>

  <text x="394" y="43.5" font-family="{FONT_MONO}" font-size="11" letter-spacing="0.8" fill="#6ea388">github.com/<tspan fill="#b8f5d6" font-weight="600">abd77o</tspan></text>

  <text x="874" y="43.5" text-anchor="end" font-family="{FONT_MONO}" font-size="10.5" letter-spacing="1.2" fill="#4d8568">EGYPT · UTC+2</text>

  <!-- Giant Recessed LED Matrix Signboard -->
  <rect x="{bx}" y="{by}" width="{bw}" height="{bh}" rx="12" fill="url(#hero-sign-bg)" stroke="#153d29" stroke-width="1.1"/>
  <g>{''.join(off_dots)}</g>
  <g filter="url(#hero-bloom)">{''.join(on_dots_glow)}</g>
  <g>{''.join(on_dots_core)}</g>

  <!-- Role & Tagline -->
  <text x="295" y="185" font-family="{FONT_MONO}" font-size="16.5" font-weight="700" fill="#e6fff2" letter-spacing="0.3">Systems &amp; Developer Tools Engineer</text>
  <text x="295" y="211" font-family="{FONT_MONO}" font-size="12.5" fill="#77b394" letter-spacing="0.2">$ <tspan fill="#4dff9e">echo</tspan> &quot;Zero-dependency builder · TypeScript · C++ · AI MCP Servers&quot;<tspan class="cursor" fill="#4dff9e"> █</tspan></text>

  <!-- Subtle divider -->
  <line x1="295" y1="226" x2="875" y2="226" stroke="#103322" stroke-width="1"/>

  <!-- Bottom Meta Pills -->
  {''.join(pill_svgs)}
</svg>
"""


def build_git_log() -> str:
    w, h = 900, 240
    entries = [
        ("3a2f0d8", "HEAD → main · v2.2.0", "Shipped DevAnvil v2.2.0 — Control Center & 18 offline studios", "2026-12-01", "#4dff9e", True),
        ("53ba9b2", "homebrew-tap", "Published Homebrew tap: brew install abd77o/tap/devanvil", "2026-12-01", "#22d3ee", False),
        ("0d882b2", "tag: v0.2.1", "7Disc Image Studio — laser-etched CD-R art & live disc preview", "2026-11-29", "#34d399", False),
        ("pr#mcp ", "upstream PR", "Submitted DevAnvil to awesome-mcp-servers (16-tool MCP server)", "2026-11-29", "#a3e635", False),
        ("f4c1b0a", "init", "Started shipping zero-dependency TypeScript & C++ tools", "2026-11-08", "#10b981", False),
    ]
    rows: list[str] = []
    y0 = 76
    step = 34
    # Vertical graph spine
    rows.append(f'<line x1="34" y1="{y0}" x2="34" y2="{y0 + step*(len(entries)-1)}" stroke="#164b31" stroke-width="2"/>')
    # Subtle side branch curve between v0.2.1 and brew
    rows.append(f'<path d="M34 {y0+step*2} C50 {y0+step*2}, 50 {y0+step}, 34 {y0+step}" fill="none" stroke="#0d6e4e" stroke-width="1.4" stroke-dasharray="3 2" opacity="0.7"/>')

    for i, (sha, ref, msg, date, col, is_head) in enumerate(entries):
        y = y0 + i * step
        badge_w = len(ref) * 6.0 + 18
        # Alternating subtle hover-style row band
        if i == 0:
            rows.append(f'<rect x="18" y="{y-14}" width="864" height="28" rx="6" fill="#091f14" stroke="#184d33" stroke-width="0.8"/>')
        node_extra = f'<circle class="head-ring" cx="34" cy="{y}" r="8" fill="none" stroke="#4dff9e" stroke-width="1.3" opacity="0.65"/>' if is_head else ""
        rows.append(
            f'{node_extra}'
            f'<circle cx="34" cy="{y}" r="4.5" fill="{col}" filter="url(#gl-bloom)"/>'
            f'<circle cx="34" cy="{y}" r="1.8" fill="#e8fff3"/>'
            f'<text x="54" y="{y+4}" font-family="{FONT_MONO}" font-size="11.2" font-weight="600" fill="{col}">{esc(sha)}</text>'
            f'<rect x="116" y="{y-9}" width="{badge_w:.1f}" height="18" rx="4" fill="#061910" stroke="{col}" stroke-opacity="0.45" stroke-width="0.9"/>'
            f'<text x="{116+badge_w/2:.1f}" y="{y+3.3}" text-anchor="middle" font-family="{FONT_MONO}" font-size="9.2" font-weight="600" fill="{col}">{esc(ref)}</text>'
            f'<text x="{126+badge_w:.1f}" y="{y+4}" font-family="{FONT_MONO}" font-size="11.6" fill="{"#e8fff3" if is_head else "#b9ebd0"}">{esc(msg)}</text>'
            f'<text x="872" y="{y+4}" text-anchor="end" font-family="{FONT_MONO}" font-size="10.8" fill="#528c70">{esc(date)}</text>'
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Git log timeline for abd77o">
  {shared_defs("gl")}
  <defs>
    <style>
      @keyframes ringPulse {{
        0%, 100% {{ r: 6; opacity: 0.75; }}
        50% {{ r: 10.5; opacity: 0.08; }}
      }}
      .head-ring {{ animation: ringPulse 2.4s ease-out infinite; }}
    </style>
  </defs>
  {card_bg("gl", w, h, 14)}

  <!-- Header -->
  <text x="24" y="34" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="#4dff9e">$ <tspan fill="#9be4bf">git log --graph --oneline --decorate -n 5</tspan></text>
  <rect x="780" y="18" width="96" height="22" rx="11" fill="#071a11" stroke="#1b593b" stroke-width="0.9"/>
  <circle cx="793" cy="29" r="2.8" fill="#4dff9e"/>
  <text x="802" y="32.5" font-family="{FONT_MONO}" font-size="9.6" font-weight="600" letter-spacing="0.8" fill="#7ff2b5">PUBLIC LOG</text>
  <line x1="20" y1="48" x2="880" y2="48" stroke="#103221" stroke-width="1"/>

  {''.join(rows)}
</svg>
"""


# Clean inline vector icons (24x24 viewBox centered at 0,0..24,24)
TECH_ITEMS: list[tuple[str, str, bool, str]] = [
    ("TypeScript", "TS", True, '<rect x="3" y="3" width="18" height="18" rx="3" fill="none" stroke="currentColor" stroke-width="1.6"/><text x="12" y="16" text-anchor="middle" font-size="9.5" font-weight="800" font-family="ui-monospace,monospace" fill="currentColor">TS</text>'),
    ("JavaScript", "JS", True, '<rect x="3" y="3" width="18" height="18" rx="3" fill="none" stroke="currentColor" stroke-width="1.6"/><text x="12" y="16" text-anchor="middle" font-size="9.5" font-weight="800" font-family="ui-monospace,monospace" fill="currentColor">JS</text>'),
    ("C++", "C++", True, '<polygon points="12,2.5 20.5,7.3 20.5,16.7 12,21.5 3.5,16.7 3.5,7.3" fill="none" stroke="currentColor" stroke-width="1.5"/><text x="12" y="15.2" text-anchor="middle" font-size="8.2" font-weight="800" font-family="ui-monospace,monospace" fill="currentColor">C++</text>'),
    ("Node.js", "NODE", True, '<polygon points="12,2.6 20,7.2 20,16.8 12,21.4 4,16.8 4,7.2" fill="none" stroke="currentColor" stroke-width="1.6"/><circle cx="12" cy="12" r="3.4" fill="none" stroke="currentColor" stroke-width="1.5"/>'),
    ("HTML / CSS", "WEB", False, '<path d="M5 4h14l-1.3 13.5L12 19.8 6.3 17.5Z" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8.5 9h7M9 13h6" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'),
    ("Shell / PS1", "SH", False, '<rect x="3" y="4" width="18" height="16" rx="2.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7.5 9.5 11 12l-3.5 2.5M12.5 15h4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'),
    ("Python", "PY", False, '<rect x="5" y="4" width="10" height="7" rx="3" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="9" y="13" width="10" height="7" rx="3" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="8" cy="7.5" r="0.9" fill="currentColor"/><circle cx="16" cy="16.5" r="0.9" fill="currentColor"/>'),
    ("Ruby", "RB", False, '<polygon points="7,4.5 17,4.5 21,9.5 12,20 3,9.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M3 9.5h18M7 4.5 12 20 17 4.5" fill="none" stroke="currentColor" stroke-width="1.1"/>'),
    ("MCP Server", "MCP", True, '<circle cx="6.5" cy="12" r="2.3" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="17.5" cy="6.5" r="2.3" fill="none" stroke="currentColor" stroke-width="1.5"/><circle cx="17.5" cy="17.5" r="2.3" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8.6 11l6.8-3.4M8.6 13l6.8 3.4" stroke="currentColor" stroke-width="1.4"/>'),
    ("OpenAPI", "API", False, '<path d="M8 7a4 4 0 0 0-4 4v2a4 4 0 0 0 4 4M16 7a4 4 0 0 1 4 4v2a4 4 0 0 1-4 4" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round"/><circle cx="12" cy="12" r="1.8" fill="currentColor"/>'),
    ("Protobuf", "PB", False, '<rect x="4" y="5" width="7" height="6" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="13" y="5" width="7" height="6" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="8.5" y="13" width="7" height="6" rx="1.2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M7.5 11v2h4.5M16.5 11v2h-4.5" fill="none" stroke="currentColor" stroke-width="1.3"/>'),
    ("Win32", "WIN", False, '<path d="M4 5.5 11 4.5V11H4ZM12.5 4.3 20 3.2V11h-7.5ZM4 12.5h7V19l-7-1ZM12.5 12.5H20V20.5l-7.5-1.1Z" fill="none" stroke="currentColor" stroke-width="1.4"/>'),
    ("ImGui", "UI", False, '<rect x="3" y="4" width="18" height="16" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M3 8.5h18M7 12.5h4M7 16h10M13 12.5h4" stroke="currentColor" stroke-width="1.5" stroke-linecap="round"/>'),
    ("CMake", "CM", False, '<polygon points="12,3.5 20.5,19.5 3.5,19.5" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M12 3.5 13 14.5M3.5 19.5l9.5-5M20.5 19.5 13 14.5" stroke="currentColor" stroke-width="1.3"/>'),
    ("Docker", "DKR", False, '<rect x="4" y="10.5" width="15" height="6.5" rx="2" fill="none" stroke="currentColor" stroke-width="1.5"/><rect x="7" y="7" width="3" height="3" fill="none" stroke="currentColor" stroke-width="1.3"/><rect x="11" y="7" width="3" height="3" fill="none" stroke="currentColor" stroke-width="1.3"/>'),
    ("GitHub CI", "CI", False, '<circle cx="12" cy="12" r="8.2" fill="none" stroke="currentColor" stroke-width="1.5"/><path d="M8.5 12.3l2.4 2.4 4.8-5.1" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>'),
]


def build_tech_stack() -> str:
    w, h = 900, 224
    cols, rows = 8, 2
    pad_x, pad_y = 22, 62
    gap_x, gap_y = 10, 10
    tw = (w - pad_x * 2 - gap_x * (cols - 1)) / cols
    th = 68

    tiles: list[str] = []
    for idx, (label, _tag, primary, icon_svg) in enumerate(TECH_ITEMS):
        r, c = divmod(idx, cols)
        tx = pad_x + c * (tw + gap_x)
        ty = pad_y + r * (th + gap_y)
        stroke = "#247d51" if primary else "#123624"
        bg = "#071b11" if primary else "#05110b"
        ic_color = "#4dff9e" if primary else "#7cc9a0"
        lbl_color = "#d6ffea" if primary else "#8ec4a7"
        top_bar = f'<rect x="{tx+18:.1f}" y="{ty+1:.1f}" width="{tw-36:.1f}" height="2" rx="1" fill="#4dff9e" fill-opacity="0.8"/>' if primary else ""
        tiles.append(
            f'<g>'
            f'<rect x="{tx:.1f}" y="{ty:.1f}" width="{tw:.1f}" height="{th}" rx="9" fill="{bg}" stroke="{stroke}" stroke-width="1"/>'
            f'{top_bar}'
            f'<g transform="translate({tx + tw/2 - 12:.1f}, {ty + 13:.1f})" color="{ic_color}">{icon_svg}</g>'
            f'<text x="{tx + tw/2:.1f}" y="{ty + 54:.1f}" text-anchor="middle" font-family="{FONT_MONO}" font-size="10.1" font-weight="{"700" if primary else "500"}" fill="{lbl_color}">{esc(label)}</text>'
            f"</g>"
        )

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Tech stack and tools used in abd77o repositories">
  {shared_defs("ts")}
  {card_bg("ts", w, h, 14)}
  <text x="24" y="34" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="#4dff9e">$ <tspan fill="#9be4bf">ls ./stack --verified-from-repos</tspan></text>
  <text x="876" y="34" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="#528c70">16 TOOLS · <tspan fill="#4dff9e">CORE HIGHLIGHTED</tspan></text>
  <line x1="20" y1="48" x2="880" y2="48" stroke="#103221" stroke-width="1"/>
  {''.join(tiles)}
</svg>
"""


def build_cli_strip() -> str:
    w, h = 900, 58
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Install DevAnvil via npx or Homebrew">
  {shared_defs("cli")}
  {card_bg("cli", w, h, 12)}
  <rect x="26" y="14" width="66" height="30" rx="6" fill="#092115" stroke="#1f6a45" stroke-width="0.9"/>
  <text x="59" y="32.5" text-anchor="middle" font-family="{FONT_MONO}" font-size="10" font-weight="700" letter-spacing="0.8" fill="#4dff9e">INSTALL</text>

  <text x="110" y="33" font-family="{FONT_MONO}" font-size="12" fill="#5a9979">$</text>
  <text x="124" y="33" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="#d9ffeb">npx <tspan fill="#4dff9e">devanvil</tspan></text>

  <line x1="246" y1="17" x2="246" y2="41" stroke="#153e29" stroke-width="1"/>

  <text x="266" y="33" font-family="{FONT_MONO}" font-size="12" fill="#5a9979">$</text>
  <text x="280" y="33" font-family="{FONT_MONO}" font-size="12" font-weight="600" fill="#d9ffeb">brew install <tspan fill="#4dff9e">abd77o/tap/devanvil</tspan></text>

  <line x1="568" y1="17" x2="568" y2="41" stroke="#153e29" stroke-width="1"/>

  <circle cx="588" cy="29" r="3" fill="#4dff9e"/>
  <text x="599" y="33" font-family="{FONT_MONO}" font-size="11.5" fill="#99e8be">Playground: <tspan fill="#4dff9e" font-weight="600">abd77o.github.io/devanvil</tspan></text>

  <text x="868" y="33" text-anchor="end" font-family="{FONT_MONO}" font-size="12" font-weight="700" fill="#4dff9e">↗</text>
</svg>
"""


def build_footer() -> str:
    w, h = 900, 62
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-label="Footer">
  {shared_defs("ft")}
  <defs>
    <style>
      @keyframes ftBlink {{
        0%, 49% {{ opacity: 1; }}
        50%, 100% {{ opacity: 0; }}
      }}
      .ft-cur {{ animation: ftBlink 1.1s steps(1) infinite; }}
    </style>
  </defs>
  {card_bg("ft", w, h, 12)}
  <text x="30" y="35" font-family="{FONT_MONO}" font-size="11.2" fill="#6ca88a"><tspan fill="#4dff9e" font-weight="700">EOF</tspan> · abd77o/abd77o · Building zero-dependency software from Egypt<tspan class="ft-cur" fill="#4dff9e"> █</tspan></text>
  <text x="870" y="35" text-anchor="end" font-family="{FONT_MONO}" font-size="10.4" fill="#4d8568">AUTO-UPDATED DAILY VIA <tspan fill="#7ef5b5">GITHUB ACTIONS</tspan></text>
</svg>
"""


def main() -> None:
    ASSETS.mkdir(parents=True, exist_ok=True)
    portrait_path = Path("/tmp/hero_portrait.jpg")
    if not portrait_path.exists():
        raise FileNotFoundError(f"Missing portrait file: {portrait_path}")

    outputs = {
        "hero.svg": build_hero(portrait_path),
        "git-log.svg": build_git_log(),
        "tech-stack.svg": build_tech_stack(),
        "cli-strip.svg": build_cli_strip(),
        "footer.svg": build_footer(),
    }
    for name, svg in outputs.items():
        p = ASSETS / name
        p.write_text(svg, encoding="utf-8")
        print(f"Wrote {p} ({len(svg.encode('utf-8')):,} bytes)")


if __name__ == "__main__":
    main()
