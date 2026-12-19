"""Render the public activity grid from the daily contribution feed."""
from datetime import datetime, timezone
from itertools import groupby
from pathlib import Path
from xml.etree import ElementTree

folder = Path('dist')
root = ElementTree.parse(folder / 'github-contribution-grid-snake.svg')
days = []
for rect in root.iter('{http://www.w3.org/2000/svg}rect'):
    classes = rect.get('class', '').split()
    if 'c' in classes:
        x, y = int(rect.get('x')), int(rect.get('y'))
        days.append((x, y, len(classes) > 1))

if not 350 <= len(days) <= 380:
    raise ValueError('Check the source SVG calendar dimensions before publishing.')

days.sort()
active = [flag for x, y, flag in days]
longest = max((len(list(run)) for flag, run in groupby(active) if flag), default=0)
updated = datetime.now(timezone.utc).strftime('%Y-%m-%d')
blocks = []
for x, y, flag in days:
    color = '#ffffff' if flag else '#30363d'
    blocks.append(f'<rect x="{x + 24}" y="{y + 69}" width="12" height="12" fill="{color}"/>')

panel = f'''<svg xmlns="http://www.w3.org/2000/svg" width="896" height="231" viewBox="0 0 896 231">
<title>Public activity · {sum(active)} active days · longest streak {longest} days</title>
<rect width="896" height="231" fill="#000"/>
<g font-family="monospace" fill="#fff" font-size="17" font-weight="bold">
<text x="26" y="37">ACTIVE DAYS  {sum(active)} / {len(days)}</text>
<text x="448" y="37" text-anchor="middle">BEST STREAK  {longest} D</text>
<text x="870" y="37" text-anchor="end">LAST 28 D  {sum(active[-28:])} ACTIVE</text>
<path d="M26 53H870M26 197H870" stroke="#6e7681"/>
{''.join(blocks)}
<g font-size="13" letter-spacing="1">
<text x="26" y="219">PUBLIC ACTIVITY  //  WHITE = ACTIVE DAY</text>
<text x="870" y="219" text-anchor="end">UPDATED  {updated} UTC</text>
</g></g></svg>'''
(folder / 'telemetry.svg').write_text(panel, encoding='utf-8')
