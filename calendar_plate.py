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
# Each diagonal shares a timed path. Narrow each square around its own
# vertical axis and reverse the perspective on the returning face.
add('''<style>
@media (prefers-reduced-motion:reduce) {
  .ripple { transform:none !important }
}
</style>''')


def draw_wave(pixels, step, start, size):
    def face(coords, inset, skew):
        w = size - 2*inset
        return ''.join(f'M{x+inset:g} {y+skew}l{w:g} {-skew}v{size}l{-w:g} {-skew}Z'
                       for x, y in coords)

    for diagonal, paths in sorted(pixels.items()):
        delay = start + step * diagonal
        add('<g class="ripple">')
        timing = f'begin="{delay:.3f}s" dur="4.8s" repeatCount="indefinite" keyTimes="0;.03;.065;.08;.115;.15;.19;1"'
        add(f'<animateTransform attributeName="transform" type="translate" values="0 0;0 -1;0 -2;0 -2;0 -1;0 0.6;0 0;0 0" {timing}/>')
        add(f'<animate attributeName="opacity" values="1;.94;.66;.68;.94;1;1;1" {timing}/>')
        for color, cells in paths.items():
            flat = face(cells, 0, 0)
            edge = face(cells, (size-1)/2, 0)
            frames = [flat, face(cells, 1, 1), edge, edge, face(cells, 1, -1), flat, flat, flat]
            add(f'<path fill="{color}" d="{flat}">')
            add(f'<animate attributeName="d" values="{";".join(frames)}" {timing}/></path>')
        add('</g>')


meters = {}
for i, (name, value) in enumerate(metrics):
    x = 108 + i * 170
    label(x, 89, name, 16, 'middle', '#c1c8d0')
    label(x, 126, f'{value:,}', 34, 'middle')
    count = ceil(12 * log10(value + 1) / log10(limit + 1))
    for j in range(12):
        y = 297 - j * 14
        color = '#fff' if j < count else '#20252b'
        for k in range(8):
            diagonal = i*12 + k + (11-j)
            cells = meters.setdefault(diagonal, {}).setdefault(color, [])
            cells.append((x-54+k*14, y))
draw_wave(meters, .047, 0, 10)

header(359, '$ github languages', 'CODE BYTES  /  PUBLIC NON-FORK REPOS')
# Round cumulative boundaries so the 800 cells always fill the matrix.
matrix = {}
used = boundary = 0
for i, (name, amount) in enumerate(rows):
    used += amount
    end = round(800 * used / total)
    color = colors.get(name, palette[i])
    for j in range(boundary, end):
        row, col = divmod(j, 40)
        cells = matrix.setdefault(row + col, {}).setdefault(color, [])
        cells.append((26+col*11, 399+row*11))
    boundary = end
    y = 417 + i * 31
    add(f'<circle cx="513" cy="{y-6}" r="6" fill="{color}"/>')
    label(534, y, name, 17)
    pct = amount / total * 100
    label(868, y, f'{pct:.1f}%' if pct >= .05 else '<0.1%', 17, 'end')
    if i + 1 < len(rows):
        add(f'<path d="M505 {y+10}H870" stroke="#24282e"/>')
draw_wave(matrix, .052, .55, 9)
label(26, 644, 'STARS + REPOS EXCLUDE FORKS', 13, color='#abb3bc')
label(870, 644, f'UPDATED  {updated} UTC', 13, 'end', '#abb3bc')
add('</g></svg>')
dashboard = ''.join(out)
ElementTree.fromstring(dashboard)
(folder / 'dashboard.svg').write_text(dashboard, encoding='utf-8')
print(metrics, rows)


# Selected projects. Only the first two are public GitHub pins.
projects = [
    ('dijkstra', 'Dijkstra-algorithm', 'Public', 'Trace the shortest path through a graph', 'and inspect each update to the min-heap.', ['python', 'graphs', 'binary heap']),
    ('hypercraft', 'HyperCraft', 'Public', 'Browse eight products and keep your cart', 'between visits, even after a reload.', ['javascript', 'html', 'css', 'localstorage']),
    ('nutritrack', 'NutriTrack', 'Private', 'Log meal portions, check nutrition totals', 'and review a week of eating habits.', ['scala', 'scalafx', 'sqlite']),
    ('dfu', 'DFU Self-Care', 'Private', 'Select a region in a foot photo and see', 'which areas influenced the model output.', ['python', 'streamlit', 'grad-cam']),
]


def save_panel(name):
    add('</g></svg>')
    content = ''.join(out)
    ElementTree.fromstring(content)
    (folder / (name + '.svg')).write_text(content, encoding='utf-8')


for slug, title, status, line1, line2, tags in projects:
    out.clear()
    add('<svg xmlns="http://www.w3.org/2000/svg" width="440" height="164" viewBox="0 0 440 164">')
    add(f'<title>{title} — {status}</title><rect x="1" y="1" width="438" height="162" rx="7" fill="none" stroke="#343941"/>')
    add('<g font-family="monospace" font-weight="bold"><path d="M20 19h14v17H20zM24 19v17M27 23h4" fill="none" stroke="#fc4b54" stroke-width="1.7"/>')
    label(46, 35, title, 19)
    add('<rect x="344" y="15" width="77" height="25" rx="12" fill="none" stroke="#48505a"/>')
    label(382, 32, status, 13, 'middle', '#c6cbd1')
    add('<g font-weight="normal" font-family="Arial,sans-serif">')
    label(20, 74, line1, 17, color='#c7ccd3')
    label(20, 96, line2, 17, color='#c7ccd3')
    add('</g>')
    x = 20
    for tag in tags:
        w = len(tag)*8.5 + 18
        add(f'<rect x="{x}" y="119" width="{w}" height="25" rx="4" fill="#1d2127"/>')
        label(x+w/2, 136, tag, 13, 'middle', '#e2e6ea')
        x += w + 7
    save_panel(slug)


# Read only the public calendar, using GitHub's own activity levels.
from datetime import date, timedelta
from html.parser import HTMLParser


class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.counts, self.key = {}, {}, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'td' and 'data-date' in a:
            self.cells[a['id']] = (date.fromisoformat(a['data-date']), int(a['data-level']))
        if tag == 'tool-tip':
            self.key = a.get('for')

    def handle_data(self, data):
        if self.key and 'contribution' in data:
            number = data.strip().split()[0].replace(',', '')
            self.counts[self.key] = 0 if number == 'No' else int(number)

    def handle_endtag(self, tag):
        if tag == 'tool-tip':
            self.key = None


today = date.fromisoformat(updated)
jan = today.replace(month=1, day=1)
origin = jan - timedelta(days=(jan.weekday()+1)%7)
feed = Calendar()
url = f'https://github.com/users/{USER}/contributions?from={jan}&to={today}'
with urlopen(Request(url, headers={'User-Agent': 'sommaluce-profile', 'Accept-Language': 'en'}), timeout=25) as res:
    feed.feed(res.read().decode())
calendar = sorted((d, feed.counts[k], level) for k, (d, level) in feed.cells.items() if jan <= d <= today)
if len(calendar) != (today-jan).days + 1:
    raise ValueError('Incomplete calendar')
run = best = contributions = 0
for d, n, level in calendar:
    contributions += n
    if d != today or n:
        run = run+1 if n else 0
    best = max(best, run)

out.clear()
add('<svg xmlns="http://www.w3.org/2000/svg" width="896" height="260" viewBox="0 0 896 260">')
add(f'<title>{today.year} · {contributions} contributions · {run} days current · {best} days longest</title>')
add('<g font-family="monospace" font-weight="bold">')
header(36, '$ github streak', f'{today.year}  /  YEAR TO DATE')
for month in range(1,13):
    first = jan.replace(month=month)
    label(65 + (first-origin).days//7*11, 91, first.strftime('%b'), 13, color='#c6cbd1')
for row, day in [(1,'Mon'),(3,'Wed'),(5,'Fri')]:
    label(26, 115+row*12, day, 13, color='#c6cbd1')
reds = ['#21252b','#651e2b','#a22232','#e93140','#ff6268']
levels = {d: level for d, n, level in calendar}
# Outline the busiest cluster near the middle without adding activity.
centers = range(18, 35)
center = max(centers, key=lambda c: sum(v for d,v in levels.items() if abs((d-origin).days//7-c)<=2))
for offset in range((jan.replace(month=12,day=31)-jan).days + 1):
    d = jan + timedelta(days=offset)
    col, row = divmod((d-origin).days, 7)
    level = levels.get(d, 0)
    color = reds[level] if d <= today else '#101215'
    edge = ' stroke="#ffb3b6" stroke-width="1.3"' if level and abs(col-center)<=2 else ''
    add(f'<rect x="{65+col*11}" y="{106+row*12}" width="9" height="9" fill="{color}"{edge}/>')
label(65, 220, 'LESS', 12, color='#aeb5bd')
for i, color in enumerate(reds):
    add(f'<rect x="{105+13*i}" y="210" width="10" height="10" fill="{color}"/>')
label(177, 220, 'MORE', 12, color='#aeb5bd')
label(646, 220, f'UPDATED  {updated}', 12, 'end', '#aeb5bd')
add('<path d="M669 70V242M690 125H870M690 184H870" stroke="#353a42"/>')
for i,(number,caption) in enumerate([(contributions,'TOTAL'),(run,'CURRENT'),(best,'LONGEST')]):
    y = 105 + i*59
    label(690, y, f'{number:,}', 27, color='#ff565f')
    label(870, y-2, caption, 15, 'end')
    if i:
        label(690, y+15, 'DAY' if number==1 else 'DAYS', 11, color='#b2b8c0')
save_panel('streak')


# Transparent profile assets for GitHub's light and dark picture sources.
import re

LIGHT = {
    '#fff': '#1f2328', '#ffffff': '#1f2328', '#000': '#ffffff',
    '#555d66': '#afb8c1', '#353a40': '#c5ced7', '#bec6cd': '#465464',
    '#bac1ca': '#465464', '#464c54': '#c6cdd5', '#c1c8d0': '#465464',
    '#20252b': '#e2e7ed', '#24282e': '#d7dde4', '#abb3bc': '#536171',
    '#343941': '#cbd3dc', '#fc4b54': '#cf222e', '#48505a': '#b8c2cd',
    '#c6cbd1': '#465464', '#c7ccd3': '#374151', '#1d2127': '#eaeef2',
    '#e2e6ea': '#303b49', '#21252b': '#e6ebf0', '#651e2b': '#ffb3b6',
    '#a22232': '#ff747d', '#e93140': '#dc2639', '#ff6268': '#a40e26',
    '#101215': '#f3f5f7', '#ffb3b6': '#74001a', '#aeb5bd': '#475569',
    '#353a42': '#cbd3dc', '#ff565f': '#c11b2f', '#b2b8c0': '#536171',
    '#f1e05a': '#d6ae00', '#ad86fa': '#8957d3', '#4b99df': '#2477bb',
}


def variants(name, art):
    light = re.sub(r'#[a-fA-F0-9]{3,6}\b', lambda m: LIGHT.get(m[0].lower(), m[0]), art)
    # Embedded SVG media queries inherit the page's actual color scheme,
    # even when the GitHub theme differs from the operating system.
    root_tag, body = art.split('>', 1)
    day = light.split('>', 1)[1].rsplit('</svg>', 1)[0]
    day = re.sub(r'\s*<(title|desc)\b[^>]*>.*?</\1>', '', day, flags=re.S)
    for ident in re.findall(r' id="([^"]+)"', day):
        day = day.replace(f'id="{ident}"', f'id="day-{ident}"')
        day = day.replace(f'#{ident}"', f'#day-{ident}"').replace(f'#{ident})', f'#day-{ident})')
    css = '<style>.day{display:none}@media(prefers-color-scheme:light){.night{display:none}.day{display:inline}}</style>'
    auto = (root_tag + '>' + css + '<g class="night">' + body.rsplit('</svg>', 1)[0]
            + '</g><g class="day">' + day + '</g></svg>')
    if name == 'dashboard':
        (folder / 'wave.svg').write_text(auto, encoding='utf-8')
        (folder / 'flip.svg').write_text(auto, encoding='utf-8')
    for theme, content in [('dark', art), ('light', light), ('auto', auto)]:
        ElementTree.fromstring(content)
        (folder / f'{name}-{theme}.svg').write_text(content, encoding='utf-8')


for name in ['dashboard', 'streak'] + [p[0] for p in projects]:
    variants(name, (folder / f'{name}.svg').read_text(encoding='utf-8'))

for name in ['stack', 'nanobots-mech']:
    art = Path(name + '.svg').read_text(encoding='utf-8')
    art = re.sub(r'<rect width="800" height="(?:250|436)" fill="#000"\s*/>', '', art)
    if name == 'stack':
        # Only the moving highlight is opaque. Keep the icon masks unchanged.
        art = art.replace('fill="#0b0d10"', 'fill="#fff" fill-opacity="0"')
        art = art.replace('attributeName="fill"', 'attributeName="fill-opacity"')
        art = art.replace('#0b0d10;#0b0d10;#fff;#fff;#0b0d10;#0b0d10', '0;0;1;1;0;0')
        assert art.count('values="0;0;1;1;0;0"') == 15
    assert '<rect width="800" height=' not in art
    variants(name, art)
