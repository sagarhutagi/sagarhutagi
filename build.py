# Inline subset copies of Schibsted Grotesk & JetBrains Mono into each SVG so GitHub renders the real typefaces.
# Run: python build.py (needs fonttools + brotli). Reads src/*.svg, writes img/*.svg.
import base64
import glob
import html
import io
import os
import re
from fontTools import subset
from fontTools.ttLib import TTFont

MEDIA = 'fonts'  # both fonts are SIL Open Font License
FONTS = {'SG': 'SchibstedGrotesk.woff2', 'JB': 'JetBrainsMono.woff2'}
os.makedirs('img', exist_ok=True)


def face(name, text):
    f = TTFont(os.path.join(MEDIA, FONTS[name]))
    s = subset.Subsetter(subset.Options(flavor='woff2', layout_features=['kern']))
    s.populate(text=text)
    s.subset(f)
    b = io.BytesIO()
    f.flavor = 'woff2'
    f.save(b)
    b64 = base64.b64encode(b.getvalue()).decode()
    return f"@font-face{{font-family:'{name}';src:url(data:font/woff2;base64,{b64}) format('woff2');font-weight:100 900}}"


for src in sorted(glob.glob('src/*.svg')):
    with open(src, 'r', encoding='utf-8') as fh:
        svg = fh.read()
    raw_text = ''.join(re.findall(r'>([^<>]+)<', re.sub(r'<style>.*?</style>', '', svg, flags=re.S))) + ' '
    text = html.unescape(raw_text)
    used = [n for n in FONTS if f"'{n}'" in svg]
    svg = svg.replace('/*FONTS*/', ''.join(face(n, text) for n in used))
    out = os.path.join('img', os.path.basename(src))
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write(svg)
    print(out, round(len(svg) / 1024), 'KB')
