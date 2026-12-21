"""Generates img/header.svg and README.md for sagarhutagi's GitHub profile.

Uses only Python stdlib. Fetches live contribution calendar, recent external PRs,
and latest writing from sagarhutagi/rust-portfolio.

Run: GH_TOKEN=... python generate.py
"""
import datetime as dt
import html
import json
import os
import re
import urllib.request

USERNAME = "sagarhutagi"
OUT_SVG = os.path.join("img", "header.svg")
OUT_README = "README.md"

os.makedirs("img", exist_ok=True)

SITE_LOGO = (
    "M 317,30 L 290,42 L 269,112 C 266.71,114.27 263.73,113.71 261.12,114.39 "
    "C 260.00,114.68 258.96,115.20 257.87,115.56 C 256.35,116.06 254.75,116.27 253.18,116.58 "
    "C 252.05,116.81 250.94,117.09 249.81,117.40 C 243.55,119.11 237.02,121.58 230.83,123.45 "
    "C 229.60,123.82 228.38,124.17 227.16,124.54 C 225.15,125.15 223.14,125.80 221.14,126.45 "
    "C 219.13,127.09 217.12,127.73 215.13,128.46 C 214.05,128.85 212.97,129.28 211.88,129.63 "
    "C 209.88,130.28 207.85,130.70 205.84,131.39 C 201.93,132.73 198.11,135.09 193.95,135.76 "
    "C 191.81,136.10 189.58,136.00 188.00,138.00 C 187.32,135.53 188.25,132.72 188.72,129.81 "
    "C 189.75,123.36 188.49,116.38 184.98,111.02 C 179.11,102.03 166.95,97.59 156.48,94.20 "
    "C 149.14,91.83 142.64,89.97 135.11,87.68 C 126.80,85.16 117.24,82.13 113.02,74.95 "
    "C 112.30,73.71 111.73,72.34 111.37,70.92 C 110.82,68.69 110.81,66.31 111.27,64.11 "
    "C 112.53,58.15 117.31,53.46 122.20,49.14 C 133.42,39.23 145.23,31.26 157.94,25.02 "
    "C 162.56,22.75 167.31,20.71 172.08,18.67 C 185.88,12.80 199.97,6.99 214.18,3.56 "
    "C 219.74,2.21 225.33,1.24 231.00,0.00 L 211,0 C 195.05,2.32 177.65,5.73 161.83,10.51 "
    "C 148.14,14.64 135.63,19.80 122.39,26.27 C 103.57,35.47 83.26,47.34 77.65,66.83 "
    "C 76.56,70.60 76.03,74.67 77.13,78.26 C 78.16,81.64 80.64,84.61 83.65,86.92 "
    "C 88.66,90.77 95.12,92.80 101.24,94.60 C 103.95,95.39 106.58,96.13 109.23,96.74 "
    "C 120.50,99.33 131.91,99.44 144.03,103.27 C 152.64,105.99 161.61,110.60 163.26,118.09 "
    "C 163.88,120.89 163.47,124.10 162.45,126.99 C 158.18,139.13 143.10,145.76 131.49,151.71 "
    "C 127.10,153.96 123.21,156.11 119.16,158.28 C 73.30,182.86 7.67,209.40 0.00,270.00 "
    "C 19.36,237.82 52.51,217.88 84.84,201.54 C 94.93,196.44 104.93,191.69 115.21,187.10 "
    "C 143.92,174.28 174.74,162.71 204.11,151.21 C 226.08,142.60 247.23,134.04 267.00,118.00 "
    "L 244,221 L 270,207 Z M 182,172 C 170.20,176.74 159.76,186.63 152.00,197.00 "
    "L 134,273 L 162,257 Z M 205,63 L 177,76 C 173.69,80.50 172.54,85.35 174.46,88.58 "
    "C 176.24,91.57 180.65,93.17 184.63,95.32 C 187.77,97.02 190.64,99.07 192.37,101.78 "
    "C 193.35,103.31 193.96,105.06 194.00,107.00 Z"
)

QUERY = """
query($login: String!) {
  user(login: $login) {
    contributionsCollection {
      contributionCalendar {
        totalContributions
        weeks {
          contributionDays {
            date
            contributionCount
          }
        }
      }
    }
    pullRequests(first: 40, orderBy: {field: CREATED_AT, direction: DESC}) {
      nodes {
        title
        state
        url
        createdAt
        repository {
          nameWithOwner
          isPrivate
        }
      }
    }
  }
}
"""


def fetch_github():
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not token:
        raise RuntimeError("Missing GH_TOKEN / GITHUB_TOKEN")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USERNAME}}).encode(),
        headers={
            "Authorization": f"bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "sagarhutagi-profile-readme",
        },
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        payload = json.loads(resp.read().decode("utf-8"))
    if "errors" in payload:
        raise RuntimeError(payload["errors"])
    return payload["data"]["user"]


def fetch_writings():
    writings = []
    try:
        req = urllib.request.Request(
            "https://raw.githubusercontent.com/sagarhutagi/rust-portfolio/main/src/app.rs",
            headers={"User-Agent": "sagarhutagi-profile-readme"},
        )
        src = urllib.request.urlopen(req, timeout=15).read().decode("utf-8", errors="replace")
        for m in re.finditer(r"BlogPost\s*\{(.*?)\n\s*content_html:", src, re.S):
            blk = m.group(1)
            slug_m = re.search(r'slug:\s*"(.*?)"', blk)
            title_m = re.search(r'title:\s*"(.*?)"', blk)
            date_m = re.search(r'date:\s*"(.*?)"', blk)
            if title_m:
                slug = slug_m.group(1) if slug_m else "my-first-foss-event-indiafoss-26"
                writings.append({
                    "title": title_m.group(1),
                    "date": date_m.group(1) if date_m else "",
                    "url": f"https://sagarhutagi.tech/blog/{slug}",
                })
    except Exception as exc:
        print("writings fetch fallback:", exc)
    if not writings:
        writings.append({
            "title": "My first FOSS event: IndiaFOSS '26",
            "date": "Oct 2, 2026",
            "url": "https://sagarhutagi.tech/blog/my-first-foss-event-indiafoss-26",
        })
    return writings[:4]


def build_svg(days, total_contribs):
    # Bucket ~365 days into 104 crisp vertical waveform bars
    n_bars = 104
    total_days = len(days)
    buckets = []
    for i in range(n_bars):
        lo = int(i * total_days / n_bars)
        hi = max(lo + 1, int((i + 1) * total_days / n_bars))
        chunk = days[lo:hi]
        count = sum(d["contributionCount"] for d in chunk)
        buckets.append((chunk[0]["date"], count))

    non_zero = sorted(c for _, c in buckets if c > 0)
    # Use 95th percentile so a single giant commit day doesn't flatten the rest
    if non_zero:
        p95_idx = min(len(non_zero) - 1, int(len(non_zero) * 0.95))
        scale_max = max(non_zero[p95_idx], 4)
    else:
        scale_max = 4

    start_x = 28.0
    total_w = 776.0
    step = total_w / n_bars
    bar_w = step - 2.6
    mid_y = 102.0
    max_h = 64.0

    rects = []
    for i, (_, count) in enumerate(buckets):
        if count <= 0:
            lvl = 0
            h = 4.0
        else:
            ratio = min(1.0, count / scale_max)
            h = max(8.0, (ratio ** 0.7) * max_h)
            if ratio >= 0.75:
                lvl = 4
            elif ratio >= 0.45:
                lvl = 3
            elif ratio >= 0.2:
                lvl = 2
            else:
                lvl = 1
        x = start_x + i * step
        y = mid_y - h / 2.0
        rects.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{bar_w:.1f}" height="{h:.1f}" rx="1" class="b{lvl}"/>'
        )

    # Month labels placed at real month boundaries
    month_names = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    month_labels = []
    last_month = None
    last_x = -999.0
    for i, (date_str, _) in enumerate(buckets):
        d = dt.date.fromisoformat(date_str)
        if d.month != last_month:
            last_month = d.month
            lx = start_x + i * step
            if lx - last_x >= 44 and lx <= start_x + total_w - 22:
                month_labels.append(
                    f'<text x="{lx:.1f}" y="152" class="m mut">{month_names[d.month - 1]}</text>'
                )
                last_x = lx

    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 832 168" width="832" height="168" role="img" aria-label="Sagar Hutagi — {total_contribs} contributions in the last 12 months">
<style>
  :root {{
    --bg: #0d1117;
    --bd: #21262d;
    --fg: #e6edf3;
    --sub: #b7b7c0;
    --mut: #7d8590;
    --acc: #39d353;
    --c0: #161b22;
    --c1: #0e4429;
    --c2: #006d32;
    --c3: #26a641;
    --c4: #39d353;
  }}
  @media (prefers-color-scheme: light) {{
    :root {{
      --bg: #ffffff;
      --bd: #d0d7de;
      --fg: #1f2328;
      --sub: #57606a;
      --mut: #6e7781;
      --acc: #1a7f37;
      --c0: #ebedf0;
      --c1: #9be9a8;
      --c2: #40c463;
      --c3: #30a14e;
      --c4: #216e39;
    }}
  }}
  .s {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Helvetica, Arial, sans-serif; }}
  .m {{ font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; font-size: 10px; }}
  .fg {{ fill: var(--fg); }}
  .sub {{ fill: var(--sub); font-size: 11px; }}
  .mut {{ fill: var(--mut); }}
  .acc {{ fill: var(--acc); }}
  .b0 {{ fill: var(--c0); }}
  .b1 {{ fill: var(--c1); }}
  .b2 {{ fill: var(--c2); }}
  .b3 {{ fill: var(--c3); }}
  .b4 {{ fill: var(--c4); }}
</style>
<rect x="0.5" y="0.5" width="831" height="167" rx="6" fill="var(--bg)" stroke="var(--bd)"/>
<g transform="translate(28, 18) scale(0.125)">
  <path fill-rule="evenodd" fill="var(--fg)" d="{SITE_LOGO}"/>
</g>
<text x="80" y="45" class="s fg" font-size="26" font-weight="800" letter-spacing="-0.8">Sagar Hutagi<tspan class="acc">.</tspan></text>
<text x="804" y="34" text-anchor="end" class="m sub">{total_contribs:,} contributions · last 12 months</text>
<text x="723" y="50" text-anchor="end" class="m mut">bar height = commits · quiet</text>
<rect x="729" y="43" width="6" height="6" rx="1" class="b0" stroke="var(--bd)" stroke-width="0.6"/>
<rect x="738" y="43" width="6" height="6" rx="1" class="b1"/>
<rect x="747" y="43" width="6" height="6" rx="1" class="b2"/>
<rect x="756" y="43" width="6" height="6" rx="1" class="b3"/>
<rect x="765" y="43" width="6" height="6" rx="1" class="b4"/>
<text x="804" y="50" text-anchor="end" class="m mut">busy</text>
{"".join(rects)}
{"".join(month_labels)}
</svg>
"""


def select_prs(nodes):
    skip_titles = {"preview", "sagar", "makeover"}
    skip_phrases = ("txt record", "domain verification", "merge the code")
    seen_repos = set()
    external = []
    for pr in nodes:
        if pr["repository"]["isPrivate"]:
            continue
        repo = pr["repository"]["nameWithOwner"]
        if repo.startswith(f"{USERNAME}/"):
            continue
        if pr["state"] == "CLOSED":
            continue
        t_low = pr["title"].strip().lower()
        if t_low in skip_titles or any(p in t_low for p in skip_phrases):
            continue
        if repo in seen_repos:
            continue
        seen_repos.add(repo)
        external.append(pr)
    return external[:4]


def build_readme(prs, writings):
    pr_lines = []
    for pr in prs:
        repo = pr["repository"]["nameWithOwner"]
        short_repo = repo.split("/")[1] if repo.startswith(("The-Embrione-Website/", "achar-pranav/")) else repo
        title = html.escape(pr["title"].strip())
        if len(title) > 68:
            title = title[:67].rstrip() + "…"
        state = pr["state"].lower()
        pr_lines.append(
            f'<p><a href="{pr["url"]}" target="_blank" rel="noopener noreferrer">{html.escape(short_repo)}</a>'
            f" — {title} <sub><code>{state}</code></sub></p>"
        )

    writing_lines = []
    for w in writings:
        date_bit = f' <sub>· {html.escape(w["date"])}</sub>' if w["date"] else ""
        writing_lines.append(
            f'<p><a href="{w["url"]}" target="_blank" rel="noopener noreferrer">{html.escape(w["title"])}</a>{date_bit}</p>'
        )

    pr_html = "\n".join(pr_lines) or "<p>No recent external PRs.</p>"
    writing_html = "\n".join(writing_lines)

    return f"""<a href="https://sagarhutagi.tech/" target="_blank" rel="noopener noreferrer"><img src="img/header.svg" width="100%" alt="Sagar Hutagi — contribution activity waveform"></a>

<p align="center">
  <samp>
    <a href="https://sagarhutagi.tech/" target="_blank" rel="noopener noreferrer">site</a> ·
    <a href="https://sagarhutagi.tech/projects" target="_blank" rel="noopener noreferrer">projects</a> ·
    <a href="https://sagarhutagi.tech/writing" target="_blank" rel="noopener noreferrer">writing</a> ·
    <a href="https://linkedin.com/in/sagarhutagi" target="_blank" rel="noopener noreferrer">linkedin</a> ·
    <a href="mailto:sagarmh6364@gmail.com" target="_blank" rel="noopener noreferrer">email</a>
  </samp>
</p>

<table>
<tr>
<td valign="top" width="52%">

### Recent PRs
{pr_html}

<sub><a href="https://github.com/sagarhutagi?tab=overview" target="_blank" rel="noopener noreferrer">More activity →</a></sub>

</td>
<td valign="top" width="48%">

### Writing
{writing_html}

<sub><a href="https://sagarhutagi.tech/writing" target="_blank" rel="noopener noreferrer">More on sagarhutagi.tech →</a></sub>

### Focus
<pre>systems  Rust · Linux · C++
web      TypeScript · React · WASM
ai       Python · PyTorch · Local LLMs</pre>

</td>
</tr>
</table>

<p align="center"><sub>CS (AI &amp; ML) @ PES University, Bengaluru · updated nightly by GitHub Actions</sub></p>
"""


def main():
    user = fetch_github()
    cal = user["contributionsCollection"]["contributionCalendar"]
    days = [d for w in cal["weeks"] for d in w["contributionDays"]]
    total_contribs = cal["totalContributions"]

    prs = select_prs(user["pullRequests"]["nodes"])
    writings = fetch_writings()

    with open(OUT_SVG, "w", encoding="utf-8") as fh:
        fh.write(build_svg(days, total_contribs))

    with open(OUT_README, "w", encoding="utf-8") as fh:
        fh.write(build_readme(prs, writings))

    print(f"Wrote {OUT_SVG} ({len(days)} days, {total_contribs} contributions) and {OUT_README} ({len(prs)} PRs, {len(writings)} posts)")


if __name__ == "__main__":
    main()
