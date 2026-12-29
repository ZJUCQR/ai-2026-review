from __future__ import annotations

import hashlib
import html
import math
import pathlib
import re
from typing import List, Tuple

ROOT = pathlib.Path(__file__).resolve().parent
SRC_MD = ROOT / "post.md"
OUT_HTML = ROOT / "index.html"
SITE_URL = "https://zjucqr.github.io/ai-2026-review/"

HEX_PILLARS = [
    ("Agents and Evolution", "#agents-and-evolution", "OpenClaw, Skydive, GPT-Live, harness, skills, RSI", "left"),
    ("Formal Math and Science", "#formal-math-and-science", "Lean 4, Riemann Hypothesis, Math 2.0, AlphaEvolve", "left"),
    ("Model Architectures", "#model-architectures", "Sparse MoE, Looped Transformer, dLLMs, TTT", "left"),
    ("Video Generation", "#video-generation", "HappyWan, Kling, MiniMax H3, MAGI-2, X-Forcing, Code2Video", "right"),
    ("World Models and Robotics", "#world-models-and-robotics", "JEPA, RUA, VLA, WAM, GPT-Ada", "right"),
    ("What Comes Next", "#what-comes-next", "World simulators, full-duplex, PRMs, System 0/1/2, RSI", "right"),
]


def slugify(text: str) -> str:
    s = text.strip().lower()
    s = re.sub(r"[^\w\s\-\u4e00-\u9fff]", "", s)
    s = re.sub(r"\s+", "-", s)
    return s


def parse_frontmatter(raw: str) -> Tuple[dict, str]:
    meta: dict = {"title": "AI in 2026 at a Glance", "tags": []}
    lines = raw.splitlines()
    if not lines or lines[0].strip() != "---":
        return meta, raw
    end_idx = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return meta, raw
    for line in lines[1:end_idx]:
        m = re.match(r"^(\w+)\s*:\s*(.+)$", line.strip())
        if not m:
            continue
        k, v = m.group(1), m.group(2).strip()
        if k == "tags":
            meta["tags"] = re.findall(r'"([^"]+)"', v)
        else:
            meta[k] = v.strip('"').strip("'")
    body = "\n".join(lines[end_idx + 1 :])
    return meta, body


def render_inline(text: str) -> str:
    code_tokens: List[str] = []

    def stash_code(m: re.Match) -> str:
        code_tokens.append(f"<code>{html.escape(m.group(1))}</code>")
        return f"\x00CODE{len(code_tokens) - 1}\x00"

    s = re.sub(r"`([^`]+)`", stash_code, text)

    link_tokens: List[str] = []

    def stash_link(m: re.Match) -> str:
        label_raw, url = m.group(1), m.group(2).strip()
        label = format_emphasis(html.escape(label_raw))
        label = re.sub(r"\x00CODE(\d+)\x00", lambda cm: code_tokens[int(cm.group(1))], label)
        ext = ' target="_blank" rel="noopener noreferrer"' if url.startswith("http") else ""
        link_tokens.append(f'<a href="{html.escape(url, quote=True)}"{ext}>{label}</a>')
        return f"\x00LINK{len(link_tokens) - 1}\x00"

    s = re.sub(r"\[([^\]]+)\]\(([^\)]+)\)", stash_link, s)

    s = html.escape(s)
    s = format_emphasis(s)

    s = re.sub(r"\x00LINK(\d+)\x00", lambda m: link_tokens[int(m.group(1))], s)
    s = re.sub(r"\x00CODE(\d+)\x00", lambda m: code_tokens[int(m.group(1))], s)
    return s


def format_emphasis(s: str) -> str:
    s = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", s)
    s = re.sub(r"(?<!\*)\*([^*]+?)\*(?!\*)", r"<em>\1</em>", s)
    return s


def inline_svg_figure(fig_html: str) -> str:
    m = re.search(r'<img\s+[^>]*src="(images/[^"]+\.svg)"[^>]*/>', fig_html)
    if not m:
        return re.sub(r"<img\s+", '<img loading="lazy" ', fig_html)
    svg_path = ROOT / m.group(1)
    if not svg_path.exists():
        return fig_html
    svg_markup = svg_path.read_text(encoding="utf-8").strip()
    svg_markup = re.sub(r'\s*<style data-standalone="1">.*?</style>\s*', "\n", svg_markup, flags=re.S)
    fig_html = fig_html[: m.start()] + f'<div class="svg-stage">{svg_markup}</div>' + fig_html[m.end() :]
    fig_html = fig_html.replace("<figure>", '<figure class="svg-figure">', 1)
    return fig_html


def build_hexagon_showcase() -> str:
    cx, cy, r = 500.0, 224.0, 142.0
    perim_angles = [240, 300, 0, 60, 120, 180]
    perim_pillar_idx = [0, 3, 4, 5, 2, 1]

    def ring_pts(radius: float) -> List[Tuple[float, float]]:
        return [
            (round(cx + radius * math.cos(math.radians(a)), 1), round(cy + radius * math.sin(math.radians(a)), 1))
            for a in perim_angles
        ]

    outer = ring_pts(r)
    mid = ring_pts(r * 0.68)
    inner = ring_pts(r * 0.39)

    outer_str = " ".join(f"{x},{y}" for x, y in outer)
    mid_str = " ".join(f"{x},{y}" for x, y in mid)
    inner_str = " ".join(f"{x},{y}" for x, y in inner)

    loop_path = f"M {outer[0][0]} {outer[0][1]} " + " ".join(f"L {x} {y}" for x, y in outer[1:]) + " Z"

    trace_defs = [
        (0, f"M 290 66 L 386 66 L {outer[0][0]} {outer[0][1]}", 290, 66),
        (3, f"M 710 66 L 614 66 L {outer[1][0]} {outer[1][1]}", 710, 66),
        (4, f"M 710 224 L {outer[2][0]} {outer[2][1]}", 710, 224),
        (5, f"M 710 382 L 614 382 L {outer[3][0]} {outer[3][1]}", 710, 382),
        (2, f"M 290 382 L 386 382 L {outer[4][0]} {outer[4][1]}", 290, 382),
        (1, f"M 290 224 L {outer[5][0]} {outer[5][1]}", 290, 224),
    ]
    traces_svg = "".join(
        f'<g class="hex-trace" data-idx="{p_idx}"><path d="{d}" /><circle cx="{px}" cy="{py}" r="2.6" /></g>'
        for p_idx, d, px, py in trace_defs
    )

    spokes_svg = "".join(
        f'<line class="hex-spoke" data-idx="{perim_pillar_idx[i]}" x1="{cx}" y1="{cy}" x2="{outer[i][0]}" y2="{outer[i][1]}" />'
        for i in range(6)
    )

    vertex_nodes = []
    for perim_i, p_idx in enumerate(perim_pillar_idx):
        _, href, _, _ = HEX_PILLARS[p_idx]
        x0, y0 = outer[perim_i]
        vertex_nodes.append(
            f'<g class="hex-vertex" data-idx="{p_idx}" data-href="{href}" transform="translate({x0} {y0})">'
            f'<circle r="14" class="hex-vertex-ring" />'
            f'<circle r="4.8" class="hex-vertex-dot" />'
            f"</g>"
        )

    left_cards = []
    right_cards = []
    for idx, (label, href, sub, side) in enumerate(HEX_PILLARS):
        card_html = (
            f'<a class="hex-card" data-idx="{idx}" href="{href}">'
            f'  <span class="hex-card-title">{html.escape(label)}</span>'
            f'  <span class="hex-card-sub">{html.escape(sub)}</span>'
            f"</a>"
        )
        if side == "left":
            left_cards.append(card_html)
        else:
            right_cards.append(card_html)

    return f"""
  <section id="hex-showcase" class="hex-showcase" aria-label="Interactive six-pillar architecture map of AI in 2026">
    <div class="hex-canvas">
      <div class="hex-stage">
        <svg class="hex-lines" viewBox="0 0 1000 448" preserveAspectRatio="xMidYMid meet">
          <defs>
            <linearGradient id="hex-stroke" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stop-color="var(--accent-bright)" />
              <stop offset="55%" stop-color="var(--accent)" />
              <stop offset="100%" stop-color="var(--accent-dim)" />
            </linearGradient>
            <radialGradient id="hex-core-glow" cx="50%" cy="50%" r="50%">
              <stop offset="0%" stop-color="var(--accent)" stop-opacity="0.20" />
              <stop offset="70%" stop-color="var(--accent)" stop-opacity="0.05" />
              <stop offset="100%" stop-color="var(--accent)" stop-opacity="0" />
            </radialGradient>
          </defs>

          <circle cx="{cx}" cy="{cy}" r="186" fill="url(#hex-core-glow)" />

          <g class="hex-traces">{traces_svg}</g>

          <polygon class="hex-ring-mid" points="{mid_str}" />
          <polygon class="hex-ring-inner" points="{inner_str}" />
          <g class="hex-spokes">{spokes_svg}</g>

          <polygon class="hex-fill" points="{outer_str}" />
          <polygon class="hex-outline" points="{outer_str}" stroke="url(#hex-stroke)" />
          <path class="hex-flow-track" d="{loop_path}" />

          <circle class="hex-packet" r="3.4">
            <animateMotion dur="7.5s" repeatCount="indefinite" path="{loop_path}" />
          </circle>
          <circle class="hex-packet hex-packet-dim" r="2.8">
            <animateMotion dur="7.5s" begin="-3.75s" repeatCount="indefinite" path="{loop_path}" />
          </circle>

          <g class="hex-center-mark" transform="translate({cx} {cy})">
            <circle r="38" class="hex-center-disc" />
            <text y="6" text-anchor="middle" class="hex-center-year">2026</text>
          </g>

          {"".join(vertex_nodes)}
        </svg>
      </div>

      <div class="hex-col hex-col-left">
        {"".join(left_cards)}
      </div>
      <div class="hex-col hex-col-right">
        {"".join(right_cards)}
      </div>
    </div>
  </section>
"""


def parse_markdown(body: str) -> Tuple[str, List[Tuple[int, str, str]], str]:
    lines = body.splitlines()
    out: List[str] = []
    toc: List[Tuple[int, str, str]] = []
    intro_paras: List[str] = []
    i = 0
    n = len(lines)
    seen_h1 = False
    in_references = False

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if not seen_h1 and stripped.startswith("# "):
            seen_h1 = True
            i += 1
            continue

        if re.match(r"^-\s+\[[^\]]+\]\(#[^\)]+\)$", stripped):
            while i < n and re.match(r"^-\s+\[[^\]]+\]\(#[^\)]+\)$", lines[i].strip()):
                i += 1
            continue

        if stripped == "---":
            if in_references:
                out.append("</div>")
                in_references = False
            out.append("<hr />")
            i += 1
            continue

        hm = re.match(r"^(#{2,3})\s+(.+)$", stripped)
        if hm:
            level = len(hm.group(1))
            title = hm.group(2).strip()
            hid = slugify(title)
            toc.append((level, title, hid))
            if in_references and level == 2:
                out.append("</div>")
                in_references = False
            if level == 2 and title.lower() == "references":
                out.append('<div class="references-section">')
                in_references = True
            out.append(
                f'<h{level} id="{hid}">{render_inline(title)}'
                f'<a class="heading-anchor" href="#{hid}" aria-label="Section link">#</a></h{level}>'
            )
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip().lower()
            code_lines: List[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            code_str = "\n".join(code_lines)
            cls = f' class="language-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(code_str)}</code></pre>")
            continue

        if stripped.startswith("<figure"):
            fig_lines = [line]
            i += 1
            while i < n and "</figure>" not in lines[i]:
                fig_lines.append(lines[i])
                i += 1
            if i < n:
                fig_lines.append(lines[i])
                i += 1
            fig_html = "\n".join(fig_lines)
            fig_html = re.sub(r"^\s*<!--.*?-->\s*\n?", "", fig_html, flags=re.M)
            fig_html = inline_svg_figure(fig_html)
            out.append(fig_html)
            continue

        if stripped.startswith("|") and i + 1 < n and re.match(r"^\s*\|[\s:\-\|]+\|\s*$", lines[i + 1]):
            headers = [c.strip() for c in stripped.strip("|").split("|")]
            i += 2
            rows: List[List[str]] = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            th_html = "".join(f"<th>{render_inline(h)}</th>" for h in headers)
            tr_html = "".join(
                "<tr>" + "".join(f"<td>{render_inline(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(
                f'<div class="table-wrap"><table><thead><tr>{th_html}</tr></thead>'
                f"<tbody>{tr_html}</tbody></table></div>"
            )
            continue

        if re.match(r"^\*[^*].+[^*]\*$", stripped):
            out.append(f'<p class="caption">{render_inline(stripped[1:-1])}</p>')
            i += 1
            continue

        if stripped.startswith("- "):
            raw_items: List[Tuple[int, str]] = []
            while i < n and lines[i].strip().startswith("- "):
                indent = len(lines[i]) - len(lines[i].lstrip(" "))
                raw_items.append((indent, lines[i].strip()[2:]))
                i += 1
            if in_references:
                ref_rows = []
                for _, it in raw_items:
                    if " · " in it:
                        lead, meta_part = it.split(" · ", 1)
                        ref_rows.append(
                            f'<li class="ref-item"><div class="ref-title">{render_inline(lead)}</div>'
                            f'<div class="ref-meta">{render_inline(meta_part)}</div></li>'
                        )
                    else:
                        ref_rows.append(f'<li class="ref-item"><div class="ref-title">{render_inline(it)}</div></li>')
                out.append('<ul class="ref-list">' + "".join(ref_rows) + "</ul>")
            else:
                groups: List[Tuple[str, List[str]]] = []
                for indent, it in raw_items:
                    if indent >= 2 and groups:
                        groups[-1][1].append(it)
                    else:
                        groups.append((it, []))
                li_parts = []
                for parent, subs in groups:
                    if subs:
                        sub_html = "".join(f"<li>{render_inline(s)}</li>" for s in subs)
                        li_parts.append(f"<li>{render_inline(parent)}<ul>{sub_html}</ul></li>")
                    else:
                        li_parts.append(f"<li>{render_inline(parent)}</li>")
                out.append("<ul>" + "".join(li_parts) + "</ul>")
            continue

        para_lines = [stripped]
        i += 1
        while i < n:
            nxt = lines[i].strip()
            if (
                not nxt
                or nxt.startswith("#")
                or nxt.startswith("```")
                or nxt.startswith("<figure")
                or nxt.startswith("|")
                or nxt.startswith("- ")
                or nxt == "---"
            ):
                break
            para_lines.append(nxt)
            i += 1
        para_text = " ".join(para_lines)
        if not toc:
            intro_paras.append(para_text)
        out.append(f"<p>{render_inline(para_text)}</p>")

    if in_references:
        out.append("</div>")

    raw_desc = intro_paras[1] if len(intro_paras) > 1 else (intro_paras[0] if intro_paras else "")
    raw_desc = re.sub(r"\[([^\]]+)\]\([^\)]+\)", r"\1", raw_desc)
    raw_desc = re.sub(r"`([^`]+)`", r"\1", raw_desc)
    raw_desc = raw_desc.replace("**", "").replace("*", "")
    sentences = [s.strip() for s in re.split(r"(?<=\.)\s+", raw_desc) if s.strip()]
    description = ""
    for s in sentences:
        candidate = f"{description} {s}".strip()
        if len(candidate) <= 200:
            description = candidate
        else:
            break
    if not description:
        description = sentences[0] if sentences else raw_desc[:160]
    return "\n\n".join(out), toc, description


def render_toc_list(toc: List[Tuple[int, str, str]]) -> str:
    items = []
    for level, title, hid in toc:
        cls = ' class="toc-sub"' if level == 3 else ""
        items.append(f'<li{cls}><a href="#{hid}">{html.escape(title)}</a></li>')
    return "<ul>\n" + "\n".join(items) + "\n</ul>"


def build() -> None:
    raw = SRC_MD.read_text(encoding="utf-8")
    meta, body = parse_frontmatter(raw)
    article_html, toc, desc = parse_markdown(body)

    title = meta.get("title", "AI in 2026 at a Glance")
    tags = meta.get("tags", [])
    tags_html = "".join(f'<span class="tag">{html.escape(t)}</span>' for t in tags)
    toc_list_html = render_toc_list(toc)
    hex_html = build_hexagon_showcase()
    og_image = f"{SITE_URL}images/og-cover.png"
    style_v = hashlib.sha256((ROOT / "assets" / "style.css").read_bytes()).hexdigest()[:8]
    js_v = hashlib.sha256((ROOT / "assets" / "main.js").read_bytes()).hexdigest()[:8]

    page = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <script>try{{var t=localStorage.getItem("theme");if(t==="light"||t==="dark")document.documentElement.setAttribute("data-theme",t);}}catch(e){{}}</script>
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(desc, quote=True)}" />
  <meta property="og:type" content="article" />
  <meta property="og:title" content="{html.escape(title, quote=True)}" />
  <meta property="og:description" content="{html.escape(desc, quote=True)}" />
  <meta property="og:url" content="{SITE_URL}" />
  <meta property="og:image" content="{og_image}" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{html.escape(title, quote=True)}" />
  <meta name="twitter:description" content="{html.escape(desc, quote=True)}" />
  <meta name="twitter:image" content="{og_image}" />
  <link rel="icon" href="favicon.ico" sizes="32x32" />
  <link rel="icon" type="image/svg+xml" href="images/favicon.svg" />
  <link rel="apple-touch-icon" sizes="180x180" href="images/favicon-180.png" />
  <link rel="stylesheet" href="assets/style.css?v={style_v}" />
</head>
<body>
  <div id="progress-bar" class="progress-bar" aria-hidden="true"></div>

  <header id="site-header" class="site-header">
    <div class="site-header-inner">
      <a class="site-brand" href="#hero-cover" aria-label="{html.escape(title, quote=True)}">
        <img class="brand-icon" src="images/favicon.svg" alt="" width="26" height="26" />
        <span class="brand-label">{html.escape(title)}</span>
      </a>
      <div class="header-actions">
        <a class="header-link" href="https://github.com/ZJUCQR/ai-2026-review" target="_blank" rel="noopener noreferrer" aria-label="GitHub repository">
          <svg class="header-icon" viewBox="0 0 16 16" fill="currentColor" aria-hidden="true"><path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z"/></svg>
          <span>GitHub</span>
        </a>
        <button id="theme-toggle" class="theme-toggle" type="button" aria-label="Toggle color theme"></button>
      </div>
    </div>
  </header>

  <section id="hero-cover" class="hero-cover">
    <div class="hero-inner">
      <div class="hero-emblem">
        <img src="images/favicon.svg" alt="" width="44" height="44" />
      </div>
      <h1 class="hero-title">{html.escape(title)}</h1>
      <div class="hero-tags">{tags_html}</div>
    </div>

    {hex_html}
  </section>

  <div id="article-start" class="page-shell">
    <aside class="toc-sidebar" aria-label="Table of contents">
      <p class="toc-sidebar-title">Contents</p>
      {toc_list_html}
    </aside>

    <main>
      <details class="toc-inline">
        <summary>Contents</summary>
        {toc_list_html}
      </details>

      <article class="post-content">
{article_html}
      </article>
    </main>
  </div>

  <script src="assets/main.js?v={js_v}"></script>
</body>
</html>
"""
    OUT_HTML.write_text(page, encoding="utf-8")
    print(f"Built {OUT_HTML} ({len(page)} bytes, {len(toc)} headings)")


if __name__ == "__main__":
    build()
