"""Build the header for Velofy's GitHub organisation README.

The header is a set of SVG files. Each one holds a <foreignObject> with plain
HTML and CSS, so the layout can use grid, container queries and CSS animation
and still render through GitHub's image proxy. Every file is written twice,
once per colour scheme, and profile/README.md picks between them with <picture>
and prefers-color-scheme.

    main-{theme}.svg         the panel: lockup and intro
    link-{slug}-{theme}.svg  one text link each, in a row under the panel

The colours, type and shapes follow the Foundry system on velofy.co: a black
panel (warm paper in light mode), cream ink, one gold accent, Switzer for text
and Fragment Mono for small labels. An image cannot load anything from outside
itself, so both fonts are embedded as base64 data URIs.

Only the standard library is used, so the workflow needs no install step.
"""

from __future__ import annotations

import base64
import html
import http.client
import pathlib
import re
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter

OUT = pathlib.Path(__file__).resolve().parent

# The intro, as on the velofy.co homepage. The second part is set in gold.
HEADLINE = ("Applied AI and security research", "for real work.")
LEDE = (
    "An applied AI and security lab in Delhi. We study how models find and fix "
    "vulnerabilities, build the tools agents run on, and publish what we measure."
)

# Text links in the row under the panel: slug, label, image width in pixels.
# Each width is the label set in Switzer at 15px, plus the arrow and a gap.
# GitHub adds 20px after each one. Five links fit two rows in the README column
# on a phone (about 308px in the browser, 358px in the app); a sixth would leave
# one link alone on a third row, so velofy.co is the panel's own link instead.
LINKS = [
    ("open-source", "Open source", 107),
    ("research", "Research", 85),
    ("bulletin", "Bulletin", 70),
    ("linkedin", "LinkedIn", 77),
    ("call", "Book a call", 92),
]
LINK_HEIGHT = 48  # a comfortable touch target when the row wraps on a phone
# The call to action is gold, as in the velofy.co navigation.
ACCENT_LINKS = {"call"}

# Foundry tokens. accent is an RGB triplet so the grid can use it at any opacity.
THEMES = {
    "dark": {
        "paper": "#000000",
        "ink": "#e6dec7",
        "accent": "200 173 134",
        "muted": "#9c9686",
        "line": "#2f2c27",
        "cell-fill": "#1d1b18",
    },
    "light": {
        "paper": "#f5efe0",
        "ink": "#17140e",
        "accent": "118 90 51",
        "muted": "#5f5849",
        "line": "#d6ccb4",
        "cell-fill": "#e8dfca",
    },
}
# Gold at rising opacity for commit levels 1 to 4.

PANEL_HEIGHT = 196
# Grid cells grow to fill the panel's width, between these sizes in pixels. Below
# the smallest size the grid keeps its newest weeks and fades out on the left.
PAD, PAD_NARROW = 28, 18
NARROW = 560  # container width below which the panel uses its phone layout
MONO_SIZE, MONO_TRACK = 11, 0.04

SWITZER_URL = "https://velofy.co/fonts/switzer/switzer-400.woff2"
SANS = '"Switzer",-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif'
MONO = '"Fragment Mono",ui-monospace,SFMono-Regular,Menlo,Consolas,monospace'


# ---------------------------------------------------------------- data


def font_face(family: str, data: str) -> str:
    if not data:
        return ""
    return (
        f'@font-face{{font-family:"{family}";font-weight:400;font-style:normal;'
        f'src:url(data:font/woff2;base64,{data}) format("woff2");}}'
    )


def switzer() -> str:
    """Switzer, base64 encoded.

    The font is not stored in this repository: its licence (the ITF Free Font
    License) lets the lab embed it in its own pages but not hand out the font
    file. velofy.co self-hosts it, so read it from there, and fall back to the
    copy embedded in the last build if the site cannot be reached.
    """
    try:
        request = urllib.request.Request(SWITZER_URL, headers={"User-Agent": "velofy-readme-header"})
        with urllib.request.urlopen(request, timeout=30) as response:
            data = response.read()
        if data[:4] == b"wOF2":
            return base64.b64encode(data).decode()
        print(f"{SWITZER_URL} did not return a woff2 file, reusing the last build's copy")
    except (OSError, http.client.HTTPException) as error:
        print(f"Could not fetch Switzer ({error}), reusing the last build's copy")
    pattern = re.compile(r'font-family:"Switzer";[^}]*?base64,([A-Za-z0-9+/=]+)\)')
    for path in sorted(OUT.glob("main-*.svg")):
        found = pattern.search(path.read_text())
        if found:
            return found.group(1)
    print("Switzer is unavailable, the header falls back to system fonts")
    return ""


def fragment_mono() -> str:
    # Fragment Mono is under the SIL Open Font License, so it ships here (fonts/).
    return base64.b64encode((OUT / "fonts" / "fragment-mono-400.woff2").read_bytes()).decode()


# ---------------------------------------------------------------- brand


def brand(name: str) -> tuple[str, str]:
    """Inner markup and viewBox of a brand SVG, recoloured to currentColor."""
    source = (OUT / "brand" / name).read_text()
    view_box = re.search(r'viewBox="([^"]+)"', source).group(1)
    inner = re.search(r"<svg[^>]*>(.*)</svg>", source, re.S).group(1)
    return inner.replace("#fff", "currentColor"), view_box


def lockup() -> str:
    mark, mark_box = brand("velofy-mark.svg")
    word, word_box = brand("velofy-wordmark.svg")
    return (
        '<span class="lockup">'
        f'<svg class="mark" viewBox="{mark_box}" xmlns="http://www.w3.org/2000/svg">{mark}</svg>'
        f'<svg class="word" viewBox="{word_box}" xmlns="http://www.w3.org/2000/svg">{word}</svg>'
        "</span>"
    )


def arrow(external: bool = True) -> str:
    """The arrow from velofy.co's text links, turned up and right for external ones."""
    turn = ' transform="rotate(-45 6 6)"' if external else ""
    return (
        '<svg class="arrow" viewBox="0 0 12 12" xmlns="http://www.w3.org/2000/svg">'
        f'<path d="M1 6h9M6.5 2.5L10 6l-3.5 3.5"{turn} fill="none" stroke="currentColor" '
        'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>'
    )


# ---------------------------------------------------------------- svg


BASE_CSS = """
*, *::before, *::after { box-sizing: border-box; }
p, h1 { margin: 0; font: inherit; }
.root { font-family: SANS; font-weight: 400; color: var(--ink); -webkit-font-smoothing: antialiased; }
.mono { font-family: MONO; font-size: MONO_SIZEpx; letter-spacing: MONO_TRACKem; text-transform: uppercase; line-height: 1; }
.fade { animation: fade 1.2s ease-out var(--delay, 0.3s) both; }
@keyframes fade { from { opacity: 0; } to { opacity: 1; } }
@keyframes rise { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
@media (prefers-reduced-motion: reduce) {
  *, *::before, *::after { animation: none !important; }
}
""".replace("SANS", SANS).replace("MONO_SIZE", str(MONO_SIZE)).replace("MONO_TRACK", str(MONO_TRACK)).replace("MONO", MONO)


def theme_css(theme: str) -> str:
    t = THEMES[theme]
    return ":root{" + "".join(f"--{k}:{v};" for k, v in t.items()) + "}"


def svg(theme: str, width: str, height: int, css: str, body: str, fonts: str) -> str:
    document = (
        f'<svg xmlns="http://www.w3.org/2000/svg" fill="none" width="{width}" height="{height}">'
        f"<style>{fonts}</style>"
        '<foreignObject width="100%" height="100%">'
        '<div xmlns="http://www.w3.org/1999/xhtml">'
        f"<style>{theme_css(theme)}{BASE_CSS}{css}</style>{body}"
        "</div></foreignObject></svg>\n"
    )
    # An image that is not well-formed XML shows as a broken icon, so refuse to
    # write one. (A bare "<" in the CSS is the usual culprit.)
    ET.fromstring(document)
    return document


def words(text: str, start: int) -> str:
    return " ".join(
        f'<span class="w" style="--i:{start + i}">{html.escape(word)}</span>'
        for i, word in enumerate(text.split())
    )


def main(theme: str, fonts: str) -> str:
    css = f"""
.panel {{
  position: relative;
  block-size: {PANEL_HEIGHT}px;
  background: var(--paper);
  border: 1px solid var(--line);
  border-radius: 4px;
  overflow: hidden;
  container-type: inline-size;
}}
.inner {{
  --pad: {PAD}px;
  block-size: 100%;
  display: grid;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  grid-template-rows: auto auto 1fr;
  column-gap: 16px;
  padding: 0 var(--pad) 24px;
}}
.bar {{ grid-column: 1 / -1; display: flex; align-items: center; justify-content: space-between; block-size: 60px; --delay: 0.1s; }}
.lockup {{ display: flex; align-items: center; gap: 11px; color: var(--ink); }}
.mark {{ inline-size: 22px; block-size: 22px; }}
.word {{ inline-size: 100px; block-size: 11.5px; }}
.place {{ color: var(--muted); }}
.headline {{
  grid-column: 1 / span 4;
  grid-row: 2;
  align-self: end;
  margin-top: 22px;
  font-size: 35px;
  line-height: 1.06;
  letter-spacing: -0.026em;
  text-wrap: balance;
}}
.headline .w {{ display: inline-block; animation: rise 0.9s cubic-bezier(0.22, 1, 0.36, 1) calc(0.25s + var(--i) * 0.06s) both; }}
.gold {{ color: rgb(var(--accent)); }}
.lede {{
  grid-column: 5 / span 2;
  grid-row: 2;
  align-self: end;
  font-size: 14.5px;
  line-height: 1.38;
  color: var(--muted);
  text-wrap: pretty;
  --delay: 0.8s;
}}
.lede-short {{ display: none; grid-column: 1 / -1; grid-row: 3; margin-top: 12px; font-size: 14.5px; line-height: 1.38; color: var(--muted); --delay: 0.8s; }}
@container (max-width: 759px) {{
  .headline {{ grid-column: 1 / -1; font-size: 32px; }}
  .lede {{ display: none; }}
  .lede-short {{ display: block; }}
}}
@container (max-width: {NARROW - 1}px) {{
  .inner {{ --pad: {PAD_NARROW}px; padding-bottom: 20px; }}
  .bar {{ block-size: 56px; }}
  .headline {{ font-size: 28px; line-height: 1.08; margin-top: 12px; }}
}}
/* Small Android phones (a README column under 300px): the headline takes three
   lines, so the short lede goes to keep the panel from crowding. */
@container (max-width: 299px) {{
  .lede-short {{ display: none; }}
}}
@container (max-width: 279px) {{
  .place {{ display: none; }}
}}
"""
    headline = (
        f"{words(HEADLINE[0], 0)} "
        f'<span class="gold">{words(HEADLINE[1], len(HEADLINE[0].split()))}</span>'
    )
    body = (
        '<div class="root panel"><div class="inner">'
        f'<div class="bar fade">{lockup()}<span class="place mono">Delhi, India</span></div>'
        f'<h1 class="headline">{headline}</h1>'
        f'<p class="lede fade">{html.escape(LEDE)}</p>'
        f'<p class="lede-short fade">{html.escape(LEDE.split(". ")[0])}.</p>'
        "</div></div>"
    )
    return svg(theme, "100%", PANEL_HEIGHT, css, body, fonts)


def link(theme: str, slug: str, label: str, width: int, index: int, fonts: str) -> str:
    css = f"""
.wrapper {{ block-size: {LINK_HEIGHT}px; display: flex; align-items: flex-start; padding-top: 12px; }}
.link {{
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 15px;
  line-height: 20px;
  letter-spacing: -0.005em;
  white-space: nowrap;
  --delay: {0.5 + index * 0.08:.2f}s;
}}
.link.gold {{ color: rgb(var(--accent)); }}
.arrow {{ inline-size: 12px; block-size: 12px; flex: none; }}
"""
    gold = " gold" if slug in ACCENT_LINKS else ""
    body = (
        '<div class="root wrapper">'
        f'<div class="link fade{gold}"><span>{html.escape(label)}</span>{arrow()}</div>'
        "</div>"
    )
    return svg(theme, str(width), LINK_HEIGHT, css, body, fonts)


def build() -> None:
    sans = font_face("Switzer", switzer())
    both = sans + font_face("Fragment Mono", fragment_mono())
    written = set()
    for theme in THEMES:
        (OUT / f"main-{theme}.svg").write_text(main(theme, both))
        for index, (slug, label, width) in enumerate(LINKS):
            name = f"link-{slug}-{theme}.svg"
            (OUT / name).write_text(link(theme, slug, label, width, index, sans))
            written.add(name)
    # A link taken out of LINKS should not leave its old images behind.
    for stale in OUT.glob("link-*.svg"):
        if stale.name not in written:
            stale.unlink()
    print(f"header written to {OUT}")


if __name__ == "__main__":
    build()
