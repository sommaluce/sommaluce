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


# Build the public profile dashboard separately from the activity calendar.
from collections import Counter
from json import load
from math import ceil, log10
from time import sleep
from urllib.parse import urlencode
from urllib.request import Request, urlopen
from xml.sax.saxutils import escape

USER = 'sommaluce'


def api(path, **params):
    url = 'https://api.github.com/' + path + '?' + urlencode(params)
    for attempt in range(3):
        try:
            with urlopen(Request(url, headers={'User-Agent': 'sommaluce-profile'}), timeout=25) as res:
                return load(res)
        except OSError:
            if attempt == 2:
                raise
            sleep(4 * (attempt + 1))


def authored(kind, extra=''):
    result = api('search/' + kind, q=f'author:{USER} {extra}'.strip(), per_page=1)
    if result['incomplete_results']:
        raise ValueError('Incomplete GitHub search')
    return result['total_count']


repos = []
page = 1
while True:
    batch = api(f'users/{USER}/repos', type='owner', per_page=100, page=page)
    repos.extend(r for r in batch if not r['fork'] and not r['private'])
    if len(batch) < 100:
        break
    page += 1

metrics = [('COMMITS', authored('commits')), ('PRS', authored('issues', 'is:pr')),
           ('ISSUES', authored('issues', 'is:issue')), ('STARS', sum(r['stargazers_count'] for r in repos)),
           ('REPOS', len(repos))]
usage = Counter()
for r in repos:
    if r['language']:
        usage.update(api('repos/' + r['full_name'] + '/languages'))
if not usage:
    raise ValueError('No public language data')

colors = {'Python': '#4b99df', 'Java': '#f49b50', 'JavaScript': '#f1e05a',
          'TypeScript': '#4279db', 'Scala': '#ef4856', 'HTML': '#fa6646',
          'CSS': '#ad86fa', 'Dart': '#22c9c2', 'Jupyter Notebook': '#ffae66',
          'Shell': '#89e051', 'C++': '#f36ca3', 'C': '#a2acb9', 'PHP': '#818cdd',
          'Kotlin': '#a97bff', 'Other': '#757d86'}
rows = usage.most_common()
if len(rows) > 7:
    rows = rows[:6] + [('Other', sum(n for _, n in rows[6:]))]
total = sum(usage.values())
palette = ['#69e2af', '#ed87d5', '#a6d85b', '#84c8ff', '#e6bb85', '#aab5ff', '#eee']
height = 660
out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="896" height="{height}" viewBox="0 0 896 {height}">',
       '<title>' + escape(' / '.join(f'{k} {v}' for k, v in metrics)) + '</title>',
       '<rect width="896" height="100%" fill="#000"/>',
       '<g font-family="monospace" font-weight="bold" fill="#fff">']
add = out.append


def label(x, y, s, size=16, anchor='start', color='#fff'):
    add(f'<text x="{x}" y="{y}" font-size="{size}" text-anchor="{anchor}" fill="{color}">{escape(s)}</text>')


def header(y, title, detail):
    label(26, y, title, 21)
    label(870, y, detail, 14, 'end', '#bac1ca')
    add(f'<path d="M26 {y+17}h844" stroke="#464c54"/>')


# A common logarithmic scale makes small nonzero totals visible.
limit = 10 ** max(1, ceil(log10(max(v for _, v in metrics))))
header(36, '$ github stats', f'PUBLIC  /  LOG SCALE  0–{limit:,}')
for i, (name, value) in enumerate(metrics):
    x = 108 + i * 170
    label(x, 89, name, 16, 'middle', '#c1c8d0')
    label(x, 126, f'{value:,}', 34, 'middle')
    count = ceil(12 * log10(value + 1) / log10(limit + 1))
    for j in range(12):
        y = 297 - j * 14
        color = '#fff' if j < count else '#20252b'
        path = ''.join(f'M{x-54+k*14} {y}h10v10h-10Z' for k in range(8))
        add(f'<path fill="{color}" d="{path}">')
        if j < count:
            add(f'<animate attributeName="opacity" values="0.12;0.12;1" keyTimes="0;{(i+j+1)*0.05:.2f};1" dur="1s" fill="freeze"/>')
        add('</path>')

header(359, '$ github languages', 'CODE BYTES  /  PUBLIC NON-FORK REPOS')
# Round cumulative boundaries so the 800 cells always fill the matrix.
used = boundary = 0
for i, (name, amount) in enumerate(rows):
    used += amount
    end = round(800 * used / total)
    color = colors.get(name, palette[i])
    cells = ''.join(f'M{26+j%40*11} {399+j//40*11}h9v9h-9Z' for j in range(boundary, end))
    if cells:
        add(f'<path d="{cells}" fill="{color}"/>')
    boundary = end
    y = 417 + i * 31
    add(f'<circle cx="513" cy="{y-6}" r="6" fill="{color}"/>')
    label(534, y, name, 17)
    pct = amount / total * 100
    label(868, y, f'{pct:.1f}%' if pct >= .05 else '<0.1%', 17, 'end')
    if i + 1 < len(rows):
        add(f'<path d="M505 {y+10}H870" stroke="#24282e"/>')
label(26, 644, 'STARS + REPOS EXCLUDE FORKS', 13, color='#abb3bc')
label(870, 644, f'UPDATED  {updated} UTC', 13, 'end', '#abb3bc')
add('</g></svg>')
dashboard = ''.join(out)
ElementTree.fromstring(dashboard)
(folder / 'dashboard.svg').write_text(dashboard, encoding='utf-8')
print(metrics, rows)
