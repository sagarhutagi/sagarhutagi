# Draws every card of the profile README into src/:
# - Hand-made / themed cards: hero (with sagarhutagi.tech logo), link buttons, terminal, banner
# - Live GitHub data: stats (with streaks), langs, heatmap, months, follow-gh, follow-li
# - Live sagarhutagi.tech data: site (featured projects from JSON-LD)
# Supports both dark (default) and light (@media prefers-color-scheme: light) themes.
# Run: GH_TOKEN=... python draw.py && python build.py
import datetime as dt
import hashlib
import html
import json
import math
import os
import re
import subprocess
import urllib.request
from collections import defaultdict

os.makedirs('src', exist_ok=True)
esc = lambda s: html.escape(str(s), quote=True)

CFG = {'linkedin_followers': 0, 'linkedin_goal': 1000, 'github_goal': 100}
if os.path.exists('config.json'):
    with open('config.json', 'r', encoding='utf-8') as fh:
        CFG.update(json.load(fh))

THEME_CSS = '''
:root{
  --bg:#0e0e11;--dot:#1e1e25;--bd:#26262d;--bd2:#2c2c34;--tile:#15151a;--term:#121217;
  --fg:#f1f1ec;--sub:#b9b9c0;--mut:#9d9da5;--dim:#7f7f88;
  --acc:#fff500;--acc-fg:#0e0e11;--acc-sub:#3d3b12;
  --bar:#2e2e36;--track:#1d1d23;
  --c0:#17171c;--c0t:#3a3a42;--c1:#3a380f;--c1t:#d8d39a;--c2:#6e6a12;--c2t:#f1f1ec;--c3:#b8b20c;--c3t:#0e0e11;--c4:#fff500;--c4t:#0e0e11;
}
@media (prefers-color-scheme:light){
  :root{
    --bg:#fafaf7;--dot:#e5e5df;--bd:#d8d8d0;--bd2:#c8c8bf;--tile:#f0f0ea;--term:#ffffff;
    --fg:#111114;--sub:#45454d;--mut:#5c5c66;--dim:#767680;
    --acc:#fff500;--acc-fg:#0e0e11;--acc-sub:#3d3b12;
    --bar:#d6d6ce;--track:#e4e4dc;
    --c0:#ecece5;--c0t:#9a9aa2;--c1:#f5f0a6;--c1t:#4a4608;--c2:#ebe054;--c2t:#2e2b04;--c3:#dfd000;--c3t:#0e0e11;--c4:#fff500;--c4t:#0e0e11;
  }
}
'''

HEAD = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="{a}">
<style>
/*FONTS*/
/*THEME*/
.s{{font-family:'SG',-apple-system,'Segoe UI',Helvetica,Arial,sans-serif}}
.m{{font-family:'JB',ui-monospace,SFMono-Regular,Menlo,monospace}}
.up{{animation:up .7s cubic-bezier(.2,.8,.2,1) both}}
@keyframes up{{from{{opacity:0;transform:translateY(12px)}}}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
'''

DOTS = '<defs><pattern id="g" width="22" height="22" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.2" fill="var(--dot)"/></pattern></defs>'


def card(w, h):
    return (
        f'<rect width="{w}" height="{h}" rx="22" fill="var(--bg)"/>'
        f'<rect width="{w}" height="{h}" rx="22" fill="url(#g)"/>'
        f'<rect x=".5" y=".5" width="{w-1}" height="{h-1}" rx="21.5" fill="none" stroke="var(--bd)"/>'
    )


# Exact logo from https://sagarhutagi.tech/favicon.svg
SITE_LOGO = '''<path fill-rule="evenodd" fill="var(--fg)" d="M 317,30 L 290,42 L 269,112 C 266.71,114.27 263.73,113.71 261.12,114.39 C 260.00,114.68 258.96,115.20 257.87,115.56 C 256.35,116.06 254.75,116.27 253.18,116.58 C 252.05,116.81 250.94,117.09 249.81,117.40 C 243.55,119.11 237.02,121.58 230.83,123.45 C 229.60,123.82 228.38,124.17 227.16,124.54 C 225.15,125.15 223.14,125.80 221.14,126.45 C 219.13,127.09 217.12,127.73 215.13,128.46 C 214.05,128.85 212.97,129.28 211.88,129.63 C 209.88,130.28 207.85,130.70 205.84,131.39 C 201.93,132.73 198.11,135.09 193.95,135.76 C 191.81,136.10 189.58,136.00 188.00,138.00 C 187.32,135.53 188.25,132.72 188.72,129.81 C 189.75,123.36 188.49,116.38 184.98,111.02 C 179.11,102.03 166.95,97.59 156.48,94.20 C 149.14,91.83 142.64,89.97 135.11,87.68 C 126.80,85.16 117.24,82.13 113.02,74.95 C 112.30,73.71 111.73,72.34 111.37,70.92 C 110.82,68.69 110.81,66.31 111.27,64.11 C 112.53,58.15 117.31,53.46 122.20,49.14 C 133.42,39.23 145.23,31.26 157.94,25.02 C 162.56,22.75 167.31,20.71 172.08,18.67 C 185.88,12.80 199.97,6.99 214.18,3.56 C 219.74,2.21 225.33,1.24 231.00,0.00 L 211,0 C 195.05,2.32 177.65,5.73 161.83,10.51 C 148.14,14.64 135.63,19.80 122.39,26.27 C 103.57,35.47 83.26,47.34 77.65,66.83 C 76.56,70.60 76.03,74.67 77.13,78.26 C 78.16,81.64 80.64,84.61 83.65,86.92 C 88.66,90.77 95.12,92.80 101.24,94.60 C 103.95,95.39 106.58,96.13 109.23,96.74 C 120.50,99.33 131.91,99.44 144.03,103.27 C 152.64,105.99 161.61,110.60 163.26,118.09 C 163.88,120.89 163.47,124.10 162.45,126.99 C 158.18,139.13 143.10,145.76 131.49,151.71 C 127.10,153.96 123.21,156.11 119.16,158.28 C 73.30,182.86 7.67,209.40 0.00,270.00 C 19.36,237.82 52.51,217.88 84.84,201.54 C 94.93,196.44 104.93,191.69 115.21,187.10 C 143.92,174.28 174.74,162.71 204.11,151.21 C 226.08,142.60 247.23,134.04 267.00,118.00 L 244,221 L 270,207 Z M 182,172 C 170.20,176.74 159.76,186.63 152.00,197.00 L 134,273 L 162,257 Z M 205,63 L 177,76 C 173.69,80.50 172.54,85.35 174.46,88.58 C 176.24,91.57 180.65,93.17 184.63,95.32 C 187.77,97.02 190.64,99.07 192.37,101.78 C 193.35,103.31 193.96,105.06 194.00,107.00 Z"/>'''


def w(name, s):
    with open(f'src/{name}.svg', 'w', encoding='utf-8') as fh:
        fh.write(s.replace('/*THEME*/', THEME_CSS.strip()))


def trunc(s, n):
    return s if len(s) <= n else s[: n - 1].rstrip() + '…'


# ---- hero ----
chips = [
    ('MERN & full-stack', 1),
    ('Rust · Python · C++', 0),
    ('AI & ML · Bangalore', 0),
]
x, cs = 208, []
for i, (t, hot) in enumerate(chips):
    cw = len(t) * 8.4 + 30
    cs.append(
        f'<g class="up" style="animation-delay:{.45 + i*.08:.2f}s">'
        f'<rect x="{x:.0f}" y="214" width="{cw:.0f}" height="36" rx="18" fill="var(--tile)" stroke="{"var(--acc)" if hot else "var(--bd2)"}"/>'
        f'<text x="{x + 15:.0f}" y="237" class="m" font-size="14" fill="var(--fg)">{esc(t)}</text></g>'
    )
    x += cw + 12

# Animated geometric wireframe + neural-net motif behind the hero logo
HERO_WIRE = '''<g transform="translate(108,150)" opacity=".55">
  <g class="spin">
    <polygon points="0,-92 80,-46 80,46 0,92 -80,46 -80,-46" fill="none" stroke="var(--bd2)" stroke-width="1.2"/>
    <polygon points="0,-64 55,-32 55,32 0,64 -55,32 -55,-32" fill="none" stroke="var(--bd)" stroke-width="1" stroke-dasharray="4 4"/>
    <line x1="0" y1="-92" x2="0" y2="92" stroke="var(--bd)" stroke-width="1"/>
    <line x1="-80" y1="-46" x2="80" y2="46" stroke="var(--bd)" stroke-width="1"/>
    <line x1="80" y1="-46" x2="-80" y2="46" stroke="var(--bd)" stroke-width="1"/>
    <circle cx="0" cy="-92" r="3" fill="var(--acc)" class="pulse"/>
    <circle cx="80" cy="46" r="3" fill="var(--acc)" class="pulse" style="animation-delay:.8s"/>
    <circle cx="-80" cy="46" r="3" fill="var(--bd2)"/>
  </g>
</g>'''

w(
    'hero',
    HEAD.format(
        w=1200,
        h=300,
        a=esc("Hi, I'm Sagar. CS (AI & ML) undergrad at PES University. I build full-stack, systems & creative tech."),
        css='.st{transform-box:fill-box;transform-origin:center;animation:st .6s cubic-bezier(.34,1.56,.64,1) .7s both}@keyframes st{from{opacity:0;transform:rotate(-14deg) scale(.6)}}.spin{transform-box:fill-box;transform-origin:center;animation:sp 48s linear infinite}@keyframes sp{to{transform:rotate(360deg)}}.pulse{animation:pu 2.4s ease-in-out infinite}@keyframes pu{0%,100%{opacity:.4}50%{opacity:1}}',
    )
    + DOTS
    + card(1200, 300)
    + f'''
{HERO_WIRE}
<g class="up" transform="translate(40,92) scale(.42)">{SITE_LOGO}</g>
<text x="206" y="118" class="s up" font-size="68" font-weight="800" letter-spacing="-2.4" fill="var(--fg)" style="animation-delay:.1s">Hi, I'm</text>
<rect x="410" y="60" width="204" height="76" rx="12" fill="var(--acc)" class="up" style="animation-delay:.2s"/>
<text x="424" y="118" class="s up" font-size="68" font-weight="800" letter-spacing="-2.4" fill="var(--acc-fg)" style="animation-delay:.2s">Sagar</text>
<text x="208" y="176" class="s up" font-size="22" fill="var(--sub)" style="animation-delay:.3s">{esc("CS (AI & ML) undergrad at PES University. I build full-stack, systems & creative tech.")}</text>
{''.join(cs)}
<g class="st"><g transform="rotate(-4 1032 70)"><rect x="926" y="44" width="212" height="50" rx="10" fill="var(--acc)"/><text x="1032" y="76" class="m" font-size="18" font-weight="700" fill="var(--acc-fg)" text-anchor="middle">sagarhutagi.tech</text></g></g>
</svg>''',
)

# ---- link buttons ----
buttons = [
    ('btn-site', 'sagarhutagi.tech', '', 1),
    ('btn-linkedin', 'LinkedIn', '@sagarhutagi', 0),
    ('btn-github', 'GitHub', '@sagarhutagi', 0),
    ('btn-email', 'Email', 'sagarmh6364@gmail.com', 0),
]
for name, label, sub, hot in buttons:
    bw = int(len(label) * 10.4 + (len(sub) * 8.5 + 16 if sub else 0) + 44)
    fg, bg, bd = ('var(--acc-fg)', 'var(--acc)', 'var(--acc)') if hot else ('var(--fg)', 'var(--tile)', 'var(--bd2)')
    sub_el = f'<tspan font-weight="400" fill="var(--mut)" font-size="14" dx="14">{esc(sub)}</tspan>' if sub else ''
    w(
        name,
        HEAD.format(w=bw, h=46, a=esc(label), css='')
        + f'''<rect x="1" y="1" width="{bw-2}" height="44" rx="12" fill="{bg}" stroke="{bd}"/>
<text x="22" y="29" class="m" font-size="17" font-weight="700" fill="{fg}">{esc(label)}{sub_el}</text>
</svg>''',
    )

# ---- bottom banner ----
w(
    'banner',
    HEAD.format(
        w=1200,
        h=140,
        a=esc('PES University Bangalore — Open to full-stack, AI/ML & creative tech collaborations. Visit sagarhutagi.tech.'),
        css='',
    )
    + DOTS
    + card(1200, 140)
    + f'''
<text x="48" y="54" class="m up" font-size="14" font-weight="600" fill="var(--mut)" letter-spacing=".5">PES UNIVERSITY · BANGALORE</text>
<text x="48" y="96" class="s up" font-size="28" font-weight="800" letter-spacing="-0.6" fill="var(--fg)" style="animation-delay:.1s">{esc("Open to full-stack, AI & ML, and creative tech collaborations")}</text>
<g class="up" style="animation-delay:.2s"><rect x="938" y="45" width="214" height="50" rx="12" fill="var(--acc)"/><text x="1045" y="76" class="m" font-size="16" font-weight="700" fill="var(--acc-fg)" text-anchor="middle">sagarhutagi.tech →</text></g>
</svg>''',
)

# ---- live GitHub numbers + languages ----
LOGIN = 'sagarhutagi'
token = os.environ.get('GH_TOKEN') or subprocess.run(['gh', 'auth', 'token'], capture_output=True, text=True).stdout.strip()
q = '''{
  user(login:"%s"){
    followers{ totalCount }
    contributionsCollection{
      contributionCalendar{
        totalContributions
        weeks{ contributionDays{ date contributionCount } }
      }
    }
    repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, orderBy:{field:PUSHED_AT, direction:DESC}){
      nodes{
        name
        pushedAt
        primaryLanguage{ name color }
        defaultBranchRef{
          target{
            ... on Commit{
              messageHeadline
              committedDate
              oid
              history(first:20){
                nodes{ committedDate }
              }
            }
          }
        }
        languages(first:10, orderBy:{field:SIZE, direction:DESC}){
          edges{ size node{ name color } }
        }
      }
    }
  }
}''' % LOGIN
req = urllib.request.Request(
    'https://api.github.com/graphql',
    json.dumps({'query': q}).encode(),
    {'Authorization': f'bearer {token}', 'User-Agent': 'profile-readme'},
)
user_data = json.load(urllib.request.urlopen(req))['data']['user']
cal = user_data['contributionsCollection']['contributionCalendar']
gh_followers = user_data['followers']['totalCount']
weeks = [[(dt.date.fromisoformat(d['date']), d['contributionCount']) for d in w_['contributionDays']] for w_ in cal['weeks']]
days = [d for w_ in weeks for d in w_]
today = days[-1][0]
fmt = lambda n: f'{n:,}'
mon = lambda d: d.strftime('%b')

months = defaultdict(int)
for d, n in days:
    months[(d.year, d.month)] += n
full = {k: v for k, v in months.items() if k != (today.year, today.month)} or months
bk = max(full, key=full.get)
stamp = f'redrawn every night · {today.day} {today.strftime("%b %Y")}'

# Streaks (item 8)
cur_streak = 0
idx = len(days) - 1
if idx >= 0 and days[idx][1] == 0:
    idx -= 1  # allow today to have 0 commits so far without breaking active streak
while idx >= 0 and days[idx][1] > 0:
    cur_streak += 1
    idx -= 1

best_streak = 0
run = 0
for _, n in days:
    if n > 0:
        run += 1
        if run > best_streak:
            best_streak = run
    else:
        run = 0

# stats: 4 tiles (item 8 includes streaks)
yr = [(d, n) for d, n in days if d > today - dt.timedelta(days=365)]
bd_day, bd_n = max(yr, key=lambda x: x[1])
tiles = [
    (fmt(cal['totalContributions']), ['contributions in', 'the last year'], 1),
    (fmt(full[bk]), ['top month,', dt.date(bk[0], bk[1], 1).strftime('%b %Y')], 0),
    (fmt(bd_n), ['best single day,', f'{bd_day.day} {bd_day.strftime("%b %Y")}'], 0),
    (f'{cur_streak}d', ['current streak,', f'best {best_streak}d'], 0),
]
ts = []
for i, (big, small, hot) in enumerate(tiles):
    x = 48 + i * 280
    fg, sub, bg = ('var(--acc-fg)', 'var(--acc-sub)', 'var(--acc)') if hot else ('var(--fg)', 'var(--mut)', 'var(--tile)')
    ts.append(
        f'''<g class="up" style="animation-delay:{.15 + i*.1:.2f}s"><rect x="{x}" y="108" width="264" height="168" rx="16" fill="{bg}" stroke="{'var(--acc)' if hot else 'var(--bd)'}"/>
<text x="{x+22}" y="180" class="s" font-size="60" font-weight="800" letter-spacing="-2.2" fill="{fg}">{esc(big)}</text>
<text x="{x+22}" y="218" class="m" font-size="14" fill="{sub}">{esc(small[0])}</text><text x="{x+22}" y="240" class="m" font-size="14" fill="{sub}">{esc(small[1])}</text></g>'''
    )
w(
    'stats',
    HEAD.format(
        w=1200,
        h=316,
        a=esc(f"On GitHub: {tiles[0][0]} contributions in the last year, {tiles[1][0]} in top month, {tiles[2][0]} single-day record, {cur_streak}d current streak (best {best_streak}d)."),
        css='',
    )
    + DOTS
    + card(1200, 316)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">On GitHub</text>
<text x="1152" y="70" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">{esc(stamp)}</text>
{''.join(ts)}
</svg>''',
)

# ---- followers: LinkedIn + GitHub (side-by-side) ----
li_env = os.environ.get('LINKEDIN_FOLLOWERS', '').strip()
li_n = int(li_env) if li_env.isdigit() else int(CFG.get('linkedin_followers') or 0)
li_goal = int(CFG.get('linkedin_goal') or 1000)
gh_goal = int(CFG.get('github_goal') or 100)

# GitHub follower card (live)
gh_pct = gh_followers / gh_goal
gh_bw = max(8, 484 * min(gh_pct, 1))
w(
    'follow-gh',
    HEAD.format(
        w=580,
        h=230,
        a=esc(f'{gh_followers} followers on GitHub, goal {gh_goal:,}. Follow.'),
        css='.bar{transform-box:fill-box;transform-origin:left;animation:gr 1.2s cubic-bezier(.2,.8,.2,1) .4s both}@keyframes gr{from{transform:scaleX(0)}}',
    )
    + DOTS
    + card(580, 230)
    + f'''
<text x="48" y="60" class="m up" font-size="14" font-weight="600" fill="var(--mut)" letter-spacing=".5">GITHUB  @SAGARHUTAGI</text>
<text x="46" y="128" class="s up" font-size="64" font-weight="800" letter-spacing="-2.4" fill="var(--fg)" style="animation-delay:.1s">{fmt(gh_followers)}<tspan class="m" font-size="18" font-weight="400" letter-spacing="0" fill="var(--mut)" dx="14">followers</tspan></text>
<rect x="48" y="152" width="484" height="10" rx="5" fill="var(--track)"/><rect x="48" y="152" width="{gh_bw:.1f}" height="10" rx="5" fill="var(--acc)" class="bar"/>
<text x="48" y="194" class="m" font-size="14" fill="var(--dim)">{gh_pct:.0%} of {gh_goal:,} goal</text>
<g class="up" style="animation-delay:.5s"><rect x="420" y="40" width="112" height="36" rx="10" fill="var(--acc)"/><text x="476" y="64" class="m" font-size="15" font-weight="700" fill="var(--acc-fg)" text-anchor="middle">follow →</text></g>
</svg>''',
)

# LinkedIn follower card (from LINKEDIN_FOLLOWERS env/var or config.json)
if li_n > 0:
    li_pct = li_n / li_goal
    li_bw = max(8, 484 * min(li_pct, 1))
    li_main = f'<text x="46" y="128" class="s up" font-size="64" font-weight="800" letter-spacing="-2.4" fill="var(--fg)" style="animation-delay:.1s">{fmt(li_n)}<tspan class="m" font-size="18" font-weight="400" letter-spacing="0" fill="var(--mut)" dx="14">followers</tspan></text>'
    li_bar = f'<rect x="48" y="152" width="484" height="10" rx="5" fill="var(--track)"/><rect x="48" y="152" width="{li_bw:.1f}" height="10" rx="5" fill="var(--acc)" class="bar"/>'
    li_sub = f'<text x="48" y="194" class="m" font-size="14" fill="var(--dim)">{li_pct:.0%} of {li_goal:,} goal</text>'
    li_a = f'{li_n} followers on LinkedIn, goal {li_goal:,}. Follow.'
else:
    li_main = '<text x="46" y="124" class="s up" font-size="44" font-weight="800" letter-spacing="-1.6" fill="var(--fg)" style="animation-delay:.1s">@sagarhutagi</text>'
    li_bar = '<rect x="48" y="152" width="484" height="10" rx="5" fill="var(--track)"/><rect x="48" y="152" width="120" height="10" rx="5" fill="var(--acc)" class="bar"/>'
    li_sub = '<text x="48" y="194" class="m" font-size="14" fill="var(--dim)">connect on linkedin · bangalore</text>'
    li_a = 'LinkedIn @sagarhutagi — connect.'

w(
    'follow-li',
    HEAD.format(
        w=580,
        h=230,
        a=esc(li_a),
        css='.bar{transform-box:fill-box;transform-origin:left;animation:gr 1.2s cubic-bezier(.2,.8,.2,1) .4s both}@keyframes gr{from{transform:scaleX(0)}}',
    )
    + DOTS
    + card(580, 230)
    + f'''
<text x="48" y="60" class="m up" font-size="14" font-weight="600" fill="var(--mut)" letter-spacing=".5">LINKEDIN</text>
{li_main}
{li_bar}
{li_sub}
<g class="up" style="animation-delay:.5s"><rect x="420" y="40" width="112" height="36" rx="10" fill="var(--acc)"/><text x="476" y="64" class="m" font-size="15" font-weight="700" fill="var(--acc-fg)" text-anchor="middle">follow →</text></g>
</svg>''',
)

# ---- item 1: languages & stack breakdown (langs.svg) ----
lang_bytes = defaultdict(int)
lang_colors = {}
for repo in user_data['repositories']['nodes']:
    for edge in repo['languages']['edges']:
        lname = edge['node']['name']
        lang_bytes[lname] += edge['size']
        if edge['node'].get('color'):
            lang_colors[lname] = edge['node']['color']

total_bytes = sum(lang_bytes.values()) or 1
top_langs = sorted(lang_bytes.items(), key=lambda kv: kv[1], reverse=True)[:6]
top_sum = sum(sz for _, sz in top_langs) or 1

seg_x = 48.0
bar_w = 1104.0
segs = []
pills = []
for i, (lname, sz) in enumerate(top_langs):
    pct = sz / total_bytes
    w_seg = bar_w * (sz / top_sum)
    col = lang_colors.get(lname, '#fff500')
    rx_attr = ' rx="6"' if i == 0 or i == len(top_langs) - 1 else ''
    segs.append(f'<rect x="{seg_x:.1f}" y="110" width="{max(w_seg - 3, 4):.1f}" height="18"{rx_attr} fill="{col}" class="up" style="animation-delay:{.15 + i*.06:.2f}s"/>')
    seg_x += w_seg

    px = 48 + (i % 3) * 372
    py = 158 + (i // 3) * 52
    pills.append(
        f'<g class="up" style="animation-delay:{.25 + i*.06:.2f}s">'
        f'<rect x="{px}" y="{py}" width="356" height="40" rx="12" fill="var(--tile)" stroke="var(--bd)"/>'
        f'<circle cx="{px + 20}" cy="{py + 20}" r="6" fill="{col}"/>'
        f'<text x="{px + 36}" y="{py + 25}" class="m" font-size="15" font-weight="700" fill="var(--fg)">{esc(lname)}</text>'
        f'<text x="{px + 338}" y="{py + 25}" class="m" font-size="14" fill="var(--mut)" text-anchor="end">{pct:.1%}</text>'
        f'</g>'
    )

w(
    'langs',
    HEAD.format(
        w=1200,
        h=280,
        a=esc('Top languages across public repositories: ' + ', '.join(f'{k} {v/total_bytes:.0%}' for k, v in top_langs)),
        css='',
    )
    + DOTS
    + card(1200, 280)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">Languages</text>
<text x="1152" y="70" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">across {len(user_data["repositories"]["nodes"])} public repos</text>
{''.join(segs)}
{''.join(pills)}
</svg>''',
)

# ---- item 7: live sagarhutagi.tech featured projects (site.svg) ----
projects = []
try:
    site_req = urllib.request.Request('https://sagarhutagi.tech/', headers={'User-Agent': 'profile-readme'})
    site_html = urllib.request.urlopen(site_req, timeout=10).read().decode('utf-8', errors='replace')
    m = re.search(r'<script type=["\']?application/ld\+json["\']?>(.*?)</script>', site_html, re.S)
    if m:
        ld = json.loads(m.group(1))
        for node in ld.get('@graph', []):
            if node.get('@type') == 'ItemList':
                for item in node.get('itemListElement', [])[:4]:
                    projects.append((item.get('name', ''), item.get('description', ''), item.get('url', 'https://sagarhutagi.tech/')))
except Exception as e:
    print('site fetch fallback:', e)

if not projects:
    projects = [
        ('PGP Encrypted Chat App', 'End-to-end encrypted messaging over Tor hidden services with client-side PGP.', 'https://sagarhutagi.tech/project/encrypted-chat'),
        ('Black Hole', 'Anonymous real-time campus social platform with ephemeral posts and midnight purges.', 'https://sagarhutagi.tech/project/black-hole'),
        ('AI Code Doctor', 'Local-first code analysis tool running language models on-device without cloud APIs.', 'https://sagarhutagi.tech/project/ai-code-doctor'),
        ('PESU Helper', 'Browser extension enhancing PESU Academy with automated PDF organization.', 'https://sagarhutagi.tech/project/pesu-helper'),
    ]

ptiles = []
for i, (pname, pdesc, _) in enumerate(projects[:4]):
    px = 48 + (i % 2) * 560
    py = 108 + (i // 2) * 116
    ptiles.append(
        f'<g class="up" style="animation-delay:{.15 + i*.08:.2f}s">'
        f'<rect x="{px}" y="{py}" width="544" height="100" rx="16" fill="var(--tile)" stroke="var(--bd)"/>'
        f'<circle cx="{px + 24}" cy="{py + 34}" r="5" fill="var(--acc)"/>'
        f'<text x="{px + 38}" y="{py + 40}" class="s" font-size="22" font-weight="800" fill="var(--fg)">{esc(trunc(pname, 34))}</text>'
        f'<text x="{px + 24}" y="{py + 70}" class="m" font-size="13" fill="var(--mut)">{esc(trunc(pdesc, 62))}</text>'
        f'</g>'
    )

w(
    'site',
    HEAD.format(
        w=1200,
        h=356,
        a=esc('Featured projects on sagarhutagi.tech: ' + ', '.join(p[0] for p in projects[:4])),
        css='',
    )
    + DOTS
    + card(1200, 356)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">Featured on <tspan fill="var(--acc)">sagarhutagi.tech</tspan></text>
<text x="1152" y="70" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">synced live</text>
{''.join(ptiles)}
</svg>''',
)

# ---- heatmap: last 26 weeks ----
last = weeks[-26:]
vals = sorted(n for w_ in last for _, n in w_ if n)
cut = [vals[int(len(vals) * f)] for f in (.25, .5, .75)] if vals else [1, 2, 3]


def shade_cls(n):
    if not n:
        return 'c0'
    lv = sum(n > c for c in cut)
    return ['c1', 'c2', 'c3', 'c4'][lv]


cells, labels, seen = [], [], set()
for ci, w_ in enumerate(last):
    x = 48 + ci * 42.4
    for d, n in w_:
        if d.month not in seen and (d.day <= 7 or ci == 0):
            seen.add(d.month)
            labels.append(f'<text x="{x:.1f}" y="112" class="m" font-size="14" fill="var(--mut)">{mon(d)}</text>')
        y = 128 + ((d.weekday() + 1) % 7) * 42.4
        cls = shade_cls(n)
        cells.append(
            f'<g class="pop" style="animation-delay:{ci*.025:.3f}s"><rect x="{x:.1f}" y="{y:.1f}" width="38" height="38" rx="7" fill="var(--{cls})"/>'
            + (f'<text x="{x+19:.1f}" y="{y+24:.1f}" class="m" font-size="{12 if n < 100 else 11}" font-weight="600" fill="var(--{cls}t)" text-anchor="middle">{n}</text>' if n else '')
            + '</g>'
        )
six = sum(n for w_ in last for _, n in w_)
legend = ''.join(f'<rect x="{1000 + k*22}" y="453" width="16" height="16" rx="4" fill="var(--c{k})"/>' for k in range(5))
w(
    'heatmap',
    HEAD.format(
        w=1200,
        h=490,
        a=esc(f'{fmt(six)} contributions in the last 6 months, shown per day.'),
        css='.pop{transform-box:fill-box;transform-origin:center;animation:pop .45s cubic-bezier(.34,1.56,.64,1) both}@keyframes pop{from{opacity:0;transform:scale(.4)}}',
    )
    + DOTS
    + card(1200, 490)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--acc)">{fmt(six)}<tspan fill="var(--fg)" font-size="22" font-weight="600" letter-spacing="0" dx="10">contributions in the last 6 months</tspan></text>
{''.join(labels)}{''.join(cells)}
<text x="48" y="466" class="m" font-size="14" fill="var(--dim)">contributions per day</text>
<text x="990" y="466" class="m" font-size="14" fill="var(--dim)" text-anchor="end">less</text>{legend}<text x="1112" y="466" class="m" font-size="14" fill="var(--dim)">more</text>
</svg>''',
)

# ---- months: last 12 months as bars ----
keys = sorted(months)[-12:]
top = max(months[k] for k in keys) or 1
bars = []
for i, k in enumerate(keys):
    n = months[k]
    h = max(3, 190 * n / top)
    x = 48 + i * 92.5
    y = 300 - h
    hot = k == bk
    bars.append(
        f'''<rect x="{x+12:.1f}" y="{y:.1f}" width="66" height="{h:.1f}" rx="6" fill="{'var(--acc)' if hot else 'var(--bar)'}" class="bar" style="animation-delay:{.1 + i*.06:.2f}s"/>
<text x="{x+45:.1f}" y="{y-10:.1f}" class="m up" font-size="14" font-weight="600" fill="{'var(--acc)' if hot else 'var(--fg)'}" text-anchor="middle" style="animation-delay:{.5 + i*.06:.2f}s">{fmt(n)}</text>
<text x="{x+45:.1f}" y="326" class="m" font-size="14" fill="var(--mut)" text-anchor="middle">{dt.date(k[0], k[1], 1).strftime("%b")}</text>'''
        + (f'<text x="{x+45:.1f}" y="346" class="m" font-size="12" fill="var(--dim)" text-anchor="middle">so far</text>' if k == (today.year, today.month) else '')
    )
first = next((months[k] for k in keys if months[k]), 0)
w(
    'months',
    HEAD.format(
        w=1200,
        h=370,
        a=esc(f'Contributions per month over the last 12 months, from {first} to {fmt(full[bk])}.'),
        css='.bar{transform-box:fill-box;transform-origin:bottom;animation:gr .9s cubic-bezier(.2,.8,.2,1) both}@keyframes gr{from{transform:scaleY(0)}}',
    )
    + DOTS
    + card(1200, 370)
    + f'''
<text x="48" y="72" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">From {first} to <tspan fill="var(--acc)">{fmt(full[bk])}</tspan> a month</text>
<line x1="48" y1="300.5" x2="1152" y2="300.5" stroke="var(--bd)"/>
{''.join(bars)}
</svg>''',
)

# ---- item 2: "Currently Shipping" live commit card (now.svg) ----
latest_repo = None
for r in user_data['repositories']['nodes']:
    ref = r.get('defaultBranchRef') or {}
    tgt = ref.get('target') or {}
    msg = tgt.get('messageHeadline') or ''
    if msg and msg != 'Redraw cards' and r['name'] != LOGIN:
        latest_repo = (r['name'], msg, tgt.get('oid', '')[:7], (tgt.get('committedDate') or '')[:10])
        break
if not latest_repo and user_data['repositories']['nodes']:
    r = user_data['repositories']['nodes'][0]
    tgt = (r.get('defaultBranchRef') or {}).get('target') or {}
    latest_repo = (r['name'], tgt.get('messageHeadline', 'Shipping code'), tgt.get('oid', '')[:7], (tgt.get('committedDate') or '')[:10])

r_name, r_msg, r_sha, r_date = latest_repo or ('sagarhutagi', 'Building full-stack & creative tech', 'main', str(today))
w(
    'now',
    HEAD.format(
        w=1200,
        h=156,
        a=esc(f'Currently shipping in {r_name}: {r_msg} ({r_sha}) on {r_date}.'),
        css='.blink{animation:bl 1.8s ease-in-out infinite}@keyframes bl{0%,100%{opacity:1}50%{opacity:.25}}',
    )
    + DOTS
    + card(1200, 156)
    + f'''
<circle cx="58" cy="48" r="6" fill="var(--acc)" class="blink"/>
<text x="74" y="53" class="m up" font-size="14" font-weight="700" fill="var(--mut)" letter-spacing=".5">CURRENTLY SHIPPING</text>
<text x="1152" y="53" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">{esc(r_sha)} · {esc(r_date)}</text>
<text x="48" y="102" class="s up" font-size="30" font-weight="800" letter-spacing="-0.8" fill="var(--fg)" style="animation-delay:.1s">{esc(trunc(r_name, 26))}<tspan class="m" font-size="18" font-weight="400" fill="var(--mut)" dx="16">{esc(trunc(r_msg, 54))}</tspan></text>
<g class="up" style="animation-delay:.2s"><rect x="1038" y="76" width="114" height="36" rx="10" fill="var(--tile)" stroke="var(--bd2)"/><text x="1095" y="99" class="m" font-size="14" font-weight="700" fill="var(--acc)" text-anchor="middle">repo →</text></g>
</svg>''',
)

# ---- item 4: 4-axis skill radar (radar.svg) ----
cx, cy, R = 228, 178, 102
rings = ''.join(
    f'<polygon points="{cx},{cy-r} {cx+r},{cy} {cx},{cy+r} {cx-r},{cy}" fill="none" stroke="var(--bd)" stroke-width="1"/>'
    for r in (34, 68, 102)
)
axes = (
    f'<line x1="{cx}" y1="{cy-R}" x2="{cx}" y2="{cy+R}" stroke="var(--bd)" stroke-width="1"/>'
    f'<line x1="{cx-R}" y1="{cy}" x2="{cx+R}" y2="{cy}" stroke="var(--bd)" stroke-width="1"/>'
)
# Scores: AI & ML=0.88, Web=0.90, Creative=0.82, Systems=0.86
pts = [(cx, cy - int(R * 0.88)), (cx + int(R * 0.90), cy), (cx, cy + int(R * 0.82)), (cx - int(R * 0.86), cy)]
poly_pts = ' '.join(f'{px},{py}' for px, py in pts)
dots_svg = ''.join(f'<circle cx="{px}" cy="{py}" r="5" fill="var(--acc)"/>' for px, py in pts)

pillars = [
    ('AI &amp; ML', 'Python · Local LLMs (Ollama) · PyTorch', 'top'),
    ('Web &amp; WASM', 'MERN Stack · TypeScript · Rust WASM', 'right'),
    ('Systems', 'Rust · C++ · Linux · Docker · Tor/PGP', 'left'),
    ('Creative Tech', 'Blender · Unity · Unreal · Premiere Pro', 'bottom'),
]
ptiles = []
for i, (ptitle, psub, _) in enumerate(pillars):
    px = 456 + (i % 2) * 356
    py = 104 + (i // 2) * 108
    ptiles.append(
        f'<g class="up" style="animation-delay:{.15 + i*.08:.2f}s">'
        f'<rect x="{px}" y="{py}" width="340" height="92" rx="14" fill="var(--tile)" stroke="var(--bd)"/>'
        f'<circle cx="{px + 22}" cy="{py + 32}" r="5" fill="var(--acc)"/>'
        f'<text x="{px + 36}" y="{py + 38}" class="s" font-size="20" font-weight="800" fill="var(--fg)">{ptitle}</text>'
        f'<text x="{px + 22}" y="{py + 66}" class="m" font-size="12" fill="var(--mut)">{esc(psub)}</text>'
        f'</g>'
    )

w(
    'radar',
    HEAD.format(
        w=1200,
        h=340,
        a=esc('Skill radar across AI & ML, Web & WASM, Systems, and Creative Tech.'),
        css='',
    )
    + DOTS
    + card(1200, 340)
    + f'''
<text x="48" y="64" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">Skill Radar</text>
<text x="1152" y="62" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">4 core pillars</text>
{rings}{axes}
<polygon points="{poly_pts}" fill="var(--acc)" fill-opacity=".18" stroke="var(--acc)" stroke-width="2.5" class="up"/>
{dots_svg}
<text x="{cx}" y="{cy-R-14}" class="m" font-size="13" font-weight="700" fill="var(--fg)" text-anchor="middle">AI &amp; ML</text>
<text x="{cx+R+14}" y="{cy+4}" class="m" font-size="13" font-weight="700" fill="var(--fg)" text-anchor="start">WEB</text>
<text x="{cx}" y="{cy+R+24}" class="m" font-size="13" font-weight="700" fill="var(--fg)" text-anchor="middle">CREATIVE</text>
<text x="{cx-R-14}" y="{cy+4}" class="m" font-size="13" font-weight="700" fill="var(--fg)" text-anchor="end">SYSTEMS</text>
{''.join(ptiles)}
</svg>''',
)

# ---- creative #1: generative "Commit DNA" artwork (dna.svg) ----
dna_seq = [sum(n for _, n in w_) for w_ in last]
dna_seed_str = ','.join(map(str, dna_seq)) + ':' + r_sha
dna_hash = hashlib.sha256(dna_seed_str.encode()).hexdigest()
max_wk = max(dna_seq) or 1
dna_paths = []
dna_nodes = []
for layer in range(7):
    pts_w = []
    phase = int(dna_hash[layer * 4 : layer * 4 + 4], 16) / 65535 * math.tau
    freq = 1.4 + layer * 0.45
    amp_base = 16 + layer * 6
    for i in range(96):
        t = i / 95
        x = 48 + t * 1104
        wk_idx = min(len(dna_seq) - 1, int(t * len(dna_seq)))
        energy = 0.25 + 0.75 * (dna_seq[wk_idx] / max_wk)
        y = 148 + math.sin(t * math.tau * freq + phase) * amp_base * energy + math.cos(t * math.tau * (freq * 0.5) - phase) * 14
        pts_w.append(f'{x:.1f},{y:.1f}')
    is_hot = layer in (2, 5)
    col = 'var(--acc)' if is_hot else 'var(--bd2)'
    op = '0.9' if is_hot else f'{0.35 + layer * 0.06:.2f}'
    sw = '2.2' if is_hot else '1.2'
    dna_paths.append(f'<polyline points="{" ".join(pts_w)}" fill="none" stroke="{col}" stroke-width="{sw}" stroke-opacity="{op}" class="up" style="animation-delay:{.1 + layer*.06:.2f}s"/>')

for wi, wtot in enumerate(dna_seq):
    if wtot >= max_wk * 0.55:
        x = 48 + (wi / max(len(dna_seq) - 1, 1)) * 1104
        dna_nodes.append(f'<circle cx="{x:.1f}" cy="148" r="{3 + 4 * (wtot / max_wk):.1f}" fill="var(--acc)" opacity=".85"/>')

w(
    'dna',
    HEAD.format(
        w=1200,
        h=250,
        a=esc(f'Generative Commit DNA waveform seeded from 26 weeks of contributions ({dna_hash[:12]}).'),
        css='',
    )
    + DOTS
    + card(1200, 250)
    + f'''
<text x="48" y="64" class="s up" font-size="30" font-weight="800" letter-spacing="-0.8" fill="var(--fg)">Commit DNA</text>
<text x="1152" y="62" class="m up" font-size="13" fill="var(--dim)" text-anchor="end">SHA256 · {dna_hash[:12]}</text>
<line x1="48" y1="148" x2="1152" y2="148" stroke="var(--bd)" stroke-dasharray="3 5"/>
{''.join(dna_paths)}
{''.join(dna_nodes)}
<text x="48" y="222" class="m" font-size="13" fill="var(--dim)">26-week contribution energy modulated into 7 harmonic layers</text>
</svg>''',
)

# ---- creative #2: 24-hour polar "Commit Clock" in IST (rhythm.svg) ----
ist_tz = dt.timezone(dt.timedelta(hours=5, minutes=30))
hour_counts = [0] * 24
for r in user_data['repositories']['nodes'][:15]:
    tgt = (r.get('defaultBranchRef') or {}).get('target') or {}
    for c in (tgt.get('history') or {}).get('nodes', []):
        ts = c.get('committedDate')
        if ts:
            dt_ist = dt.datetime.fromisoformat(ts.replace('Z', '+00:00')).astimezone(ist_tz)
            hour_counts[dt_ist.hour] += 1

total_sampled = sum(hour_counts) or 1
max_hr = max(hour_counts) or 1
peak_hr = hour_counts.index(max_hr)
peak_end = (peak_hr + 2) % 24
persona = 'Night Owl' if (peak_hr >= 21 or peak_hr < 5) else ('Early Bird' if peak_hr < 11 else 'Day Builder')

rcx, rcy, r_max, r_min = 228, 178, 108, 28
clock_rings = ''.join(
    f'<circle cx="{rcx}" cy="{rcy}" r="{rr}" fill="none" stroke="var(--bd)" stroke-width="1"/>'
    for rr in (28, 55, 82, 108)
)
wedges = []
for h_idx, cnt in enumerate(hour_counts):
    ang = (h_idx / 24) * math.tau - math.pi / 2
    r_len = r_min + (r_max - r_min) * (cnt / max_hr) if cnt else r_min + 4
    x1 = rcx + r_min * math.cos(ang)
    y1 = rcy + r_min * math.sin(ang)
    x2 = rcx + r_len * math.cos(ang)
    y2 = rcy + r_len * math.sin(ang)
    is_peak = cnt == max_hr and cnt > 0
    col = 'var(--acc)' if is_peak else ('var(--sub)' if cnt >= max_hr * 0.5 else 'var(--bd2)')
    sw = '6' if is_peak else '4'
    wedges.append(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" stroke="{col}" stroke-width="{sw}" stroke-linecap="round"/>')

hour_labels = (
    f'<text x="{rcx}" y="{rcy - r_max - 12}" class="m" font-size="12" fill="var(--mut)" text-anchor="middle">00:00</text>'
    f'<text x="{rcx + r_max + 12}" y="{rcy + 4}" class="m" font-size="12" fill="var(--mut)" text-anchor="start">06:00</text>'
    f'<text x="{rcx}" y="{rcy + r_max + 20}" class="m" font-size="12" fill="var(--mut)" text-anchor="middle">12:00</text>'
    f'<text x="{rcx - r_max - 12}" y="{rcy + 4}" class="m" font-size="12" fill="var(--mut)" text-anchor="end">18:00</text>'
)

rhythm_tiles = [
    ('PEAK WINDOW (IST)', f'{peak_hr:02d}:00 – {peak_end:02d}:00', f'{max_hr} commits in peak hour', 1),
    ('CODING RHYTHM', persona, f'{sum(hour_counts)} recent commits sampled', 0),
]
rt_svg = []
for i, (lbl, big, sub, hot) in enumerate(rhythm_tiles):
    rx = 460 + i * 356
    fg, s_col, bg = ('var(--acc-fg)', 'var(--acc-sub)', 'var(--acc)') if hot else ('var(--fg)', 'var(--mut)', 'var(--tile)')
    rt_svg.append(
        f'<g class="up" style="animation-delay:{.15 + i*.1:.2f}s">'
        f'<rect x="{rx}" y="106" width="336" height="148" rx="16" fill="{bg}" stroke="{"var(--acc)" if hot else "var(--bd)"}"/>'
        f'<text x="{rx + 22}" y="140" class="m" font-size="13" font-weight="700" fill="{s_col}">{esc(lbl)}</text>'
        f'<text x="{rx + 22}" y="196" class="s" font-size="38" font-weight="800" letter-spacing="-1.2" fill="{fg}">{esc(big)}</text>'
        f'<text x="{rx + 22}" y="232" class="m" font-size="13" fill="{s_col}">{esc(sub)}</text>'
        f'</g>'
    )

w(
    'rhythm',
    HEAD.format(
        w=1200,
        h=340,
        a=esc(f'24-hour IST commit clock: {persona}, peak window {peak_hr:02d}:00 to {peak_end:02d}:00 IST.'),
        css='',
    )
    + DOTS
    + card(1200, 340)
    + f'''
<text x="48" y="64" class="s up" font-size="34" font-weight="800" letter-spacing="-1" fill="var(--fg)">Commit Clock</text>
<text x="1152" y="62" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">IST (UTC+05:30)</text>
{clock_rings}{''.join(wedges)}{hour_labels}
<circle cx="{rcx}" cy="{rcy}" r="8" fill="var(--acc)"/>
{''.join(rt_svg)}
<text x="460" y="290" class="m" font-size="13" fill="var(--dim)">24h radial distribution across recent public commits</text>
</svg>''',
)

# ---- creative #3: animated "Black Hole" accretion disk (blackhole.svg) ----
w(
    'blackhole',
    HEAD.format(
        w=1200,
        h=220,
        a=esc('Event Horizon — animated Black Hole accretion disk centerpiece.'),
        css='.orb1{transform-box:fill-box;transform-origin:center;animation:sp1 22s linear infinite}@keyframes sp1{to{transform:rotate(360deg)}}.orb2{transform-box:fill-box;transform-origin:center;animation:sp2 36s linear infinite reverse}@keyframes sp2{to{transform:rotate(360deg)}}',
    )
    + DOTS
    + card(1200, 220)
    + f'''
<g transform="translate(600,110)">
  <ellipse cx="0" cy="0" rx="220" ry="42" fill="none" stroke="var(--bd)" stroke-width="1" transform="rotate(-10)"/>
  <ellipse cx="0" cy="0" rx="170" ry="30" fill="none" stroke="var(--acc)" stroke-width="1.5" stroke-opacity=".55" stroke-dasharray="14 10" transform="rotate(-10)" class="orb1"/>
  <ellipse cx="0" cy="0" rx="124" ry="20" fill="none" stroke="var(--fg)" stroke-width="1.2" stroke-opacity=".45" stroke-dasharray="6 8" transform="rotate(-10)" class="orb2"/>
  <circle cx="0" cy="0" r="46" fill="none" stroke="var(--acc)" stroke-width="2" stroke-opacity=".75"/>
  <circle cx="0" cy="0" r="38" fill="#050507" stroke="var(--acc)" stroke-width="1.5"/>
  <circle cx="-130" cy="-24" r="3" fill="var(--acc)" transform="rotate(-10)"/>
  <circle cx="155" cy="18" r="2.5" fill="var(--fg)" transform="rotate(-10)"/>
</g>
<text x="48" y="64" class="m up" font-size="13" font-weight="700" fill="var(--mut)" letter-spacing=".8">EVENT HORIZON</text>
<text x="48" y="168" class="m up" font-size="13" fill="var(--dim)">BLACK HOLE · BLENDER · UNREAL</text>
<text x="1152" y="64" class="m up" font-size="13" fill="var(--dim)" text-anchor="end">ZERO TRACE</text>
<text x="1152" y="168" class="m up" font-size="13" fill="var(--acc)" text-anchor="end">24H EPHEMERAL</text>
</svg>''',
)

# ---- creative #4: repo-to-language constellation graph (graph.svg) ----
g_repos = [r for r in user_data['repositories']['nodes'] if r.get('primaryLanguage')][:6]
hub_langs = []
for r in g_repos:
    ln = r['primaryLanguage']['name']
    if ln not in [h[0] for h in hub_langs]:
        hub_langs.append((ln, r['primaryLanguage'].get('color') or '#fff500'))
hub_langs = hub_langs[:4]

hub_pos = {}
for i, (ln, lcol) in enumerate(hub_langs):
    hx = 260 + i * 225
    hy = 115
    hub_pos[ln] = (hx, hy, lcol)

edges_svg = []
repo_nodes_svg = []
for i, r in enumerate(g_repos):
    rx = 130 + i * 188
    ry = 258 + (18 if i % 2 else -14)
    ln = r['primaryLanguage']['name']
    hx, hy, lcol = hub_pos.get(ln, (600, 115, '#fff500'))
    edges_svg.append(
        f'<line x1="{hx}" y1="{hy}" x2="{rx}" y2="{ry}" stroke="{lcol}" stroke-opacity=".45" stroke-width="1.8"/>'
        f'<line x1="{hx}" y1="{hy}" x2="{rx}" y2="{ry}" stroke="var(--acc)" stroke-width="2" stroke-dasharray="6 24" class="sig"/>'
    )
    repo_nodes_svg.append(
        f'<g class="up" style="animation-delay:{.2 + i*.06:.2f}s">'
        f'<rect x="{rx - 76}" y="{ry - 22}" width="152" height="44" rx="12" fill="var(--tile)" stroke="var(--bd2)"/>'
        f'<circle cx="{rx - 56}" cy="{ry}" r="5" fill="{lcol}"/>'
        f'<text x="{rx - 44}" y="{ry + 5}" class="m" font-size="13" font-weight="700" fill="var(--fg)">{esc(trunc(r["name"], 13))}</text>'
        f'</g>'
    )

hub_nodes_svg = []
for ln, (hx, hy, lcol) in hub_pos.items():
    hub_nodes_svg.append(
        f'<g class="up">'
        f'<rect x="{hx - 64}" y="{hy - 22}" width="128" height="44" rx="22" fill="var(--acc-fg)" stroke="{lcol}" stroke-width="2"/>'
        f'<circle cx="{hx - 40}" cy="{hy}" r="6" fill="{lcol}"/>'
        f'<text x="{hx - 26}" y="{hy + 5}" class="m" font-size="14" font-weight="700" fill="#f1f1ec">{esc(ln)}</text>'
        f'</g>'
    )

w(
    'graph',
    HEAD.format(
        w=1200,
        h=340,
        a=esc('Repository to language constellation graph.'),
        css='.sig{animation:sg 2.4s linear infinite}@keyframes sg{to{stroke-dashoffset:-60}}',
    )
    + DOTS
    + card(1200, 340)
    + f'''
<text x="48" y="60" class="s up" font-size="32" font-weight="800" letter-spacing="-1" fill="var(--fg)">Constellation</text>
<text x="1152" y="58" class="m up" font-size="14" fill="var(--dim)" text-anchor="end">repos ↔ languages</text>
{''.join(edges_svg)}
{''.join(hub_nodes_svg)}
{''.join(repo_nodes_svg)}
</svg>''',
)

# ---- creative #5: upgraded terminal with live git log -1 & SHA256 randomart ----
# Deterministic 13x5 ASCII randomart from dna_hash
ART_CHARS = ' .o+=*BOX@%&#/^E'
grid = [[0] * 13 for _ in range(5)]
px_a, py_a = 6, 2
for byte_hex in [dna_hash[i : i + 2] for i in range(0, 32, 2)]:
    val = int(byte_hex, 16)
    for step in range(4):
        bits = (val >> (step * 2)) & 3
        px_a = max(0, min(12, px_a + (1 if bits & 1 else -1)))
        py_a = max(0, min(4, py_a + (1 if bits & 2 else -1)))
        grid[py_a][px_a] = min(len(ART_CHARS) - 1, grid[py_a][px_a] + 1)

art_lines = ['+--[SHA256-DNA]--+']
for row in grid:
    art_lines.append('| ' + ''.join(ART_CHARS[v] for v in row) + '  |')
art_lines.append('+-----[SAGAR]----+')

lines = [
    ('$', 'whoami', 'p'),
    ('', 'sagar hutagi  ·  b.tech cse (ai & ml)  ·  bangalore', 'b'),
    ('', 'Building full-stack web apps, systems code, and 3D / game experiences.', 'o'),
    ('$', 'cat stack.txt', 'p'),
    ('→', 'web:       MERN Stack · MySQL · Git · GitHub', 'n'),
    ('→', 'code:      C++ · Python · C# · Rust · DSA', 'n'),
    ('→', 'infra:     Docker · Linux · Terminal', 'n'),
    ('→', 'creative:  Blender · Unity · Unreal Engine · Premiere Pro', 'n'),
    ('$', 'git log -1 --oneline', 'p'),
    ('→', f'{r_sha}  {r_name}: {trunc(r_msg, 46)}', 'n'),
]
y, out = 112, []
for i, (p, t, k) in enumerate(lines):
    if k == 'p' and i:
        y += 12
    d = 0.35 + i * 0.24
    pc = 'var(--acc)' if p == '$' else 'var(--dim)'
    tc = {'p': 'var(--fg)', 'b': 'var(--fg)', 'o': 'var(--sub)', 'n': 'var(--sub)'}[k]
    fw = '700' if k in 'pb' else '400'
    out.append(
        f'<g class="ty" style="animation-delay:{d:.2f}s">'
        + (f'<text x="64" y="{y}" class="m" font-size="18" font-weight="700" fill="{pc}">{esc(p)}</text>' if p else '')
        + f'<text x="{90 if p else 64}" y="{y}" class="m" font-size="18" font-weight="{fw}" fill="{tc}">{esc(t)}</text></g>'
    )
    y += 34

# Render randomart box on the right side of the terminal
art_svg = []
for ai, aline in enumerate(art_lines):
    art_svg.append(f'<text x="900" y="{132 + ai * 24}" class="m" font-size="14" fill="{"var(--acc)" if ai in (0, len(art_lines)-1) else "var(--mut)"}">{esc(aline)}</text>')

H = y + 52
out.append(
    f'<g class="ty" style="animation-delay:{.35 + len(lines)*.24:.2f}s">'
    f'<text x="64" y="{y + 12}" class="m" font-size="18" font-weight="700" fill="var(--acc)">$</text>'
    f'<rect x="90" y="{y - 3}" width="11" height="20" fill="var(--acc)" class="bl"/></g>'
)
w(
    'terminal',
    HEAD.format(
        w=1200,
        h=H + 20,
        a=esc('whoami: Sagar Hutagi, B.Tech CSE (AI & ML) at PES University, Bangalore.'),
        css='.ty{animation:ty .5s steps(18) both}@keyframes ty{from{clip-path:inset(0 100% 0 0)}}.bl{animation:bl 1.1s steps(1) infinite}@keyframes bl{50%{opacity:0}}',
    )
    + DOTS
    + card(1200, H + 20)
    + f'''
<rect x="24" y="24" width="1152" height="{H - 28}" rx="14" fill="var(--term)" stroke="var(--bd)"/>
<circle cx="50" cy="52" r="6" fill="#ff6b6b"/><circle cx="70" cy="52" r="6" fill="var(--bd2)"/><circle cx="90" cy="52" r="6" fill="var(--acc)"/>
<text x="600" y="57" class="m" font-size="14" fill="var(--dim)" text-anchor="middle">sagar@sagarhutagi: ~</text>
<line x1="24" y1="76" x2="1176" y2="76" stroke="var(--bd)"/>
{''.join(out)}
<g class="up" style="animation-delay:1.8s">{''.join(art_svg)}</g>
</svg>''',
)

print('drawn', today, '| last year:', cal['totalContributions'], '| top month:', full[bk], '| streak:', cur_streak, 'best:', best_streak, '| gh followers:', gh_followers, '| langs:', len(top_langs), '| site projects:', len(projects), '| now:', r_name, '| peak IST:', f'{peak_hr:02d}:00')
