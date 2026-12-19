"""Turn the public contribution cells in the generated SVG into a star calendar."""
from pathlib import Path
from xml.etree import ElementTree

folder = Path('dist')
root = ElementTree.parse(folder / 'github-contribution-grid-snake.svg')
stars = []
for rect in root.iter('{http://www.w3.org/2000/svg}rect'):
    classes = rect.get('class', '').split()
    if 'c' not in classes:
        continue
    x, y = int(rect.get('x')), int(rect.get('y'))
    if len(classes) == 1:
        stars.append(f'<circle cx="{x}" cy="{y}" r="1.5" fill="#51504a"/>')
    else:
        delay = -((x + 3 * y) % 13) / 2
        stars.append(f'<g transform="translate({x} {y}) scale(.78)"><use class="pulse" '
                     f'style="animation-delay:{delay}s" xlink:href="#star"/></g>')

if not 350 <= len(stars) <= 380:
    raise ValueError('Unexpected calendar dimensions. Check the source SVG format.')

plate = '''<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="1080" height="234" viewBox="0 0 1080 234" role="img">
<title>Contribution calendar · Each gold star marks an active day</title>
<style>
 text{font-family:Georgia,'Times New Roman',serif;fill:#f3e2bf;text-anchor:middle} .label{font-family:'Courier New',monospace;letter-spacing:3px;font-size:13px;fill:#dab981} .spin,.rev,.slow{animation:turn 48s linear infinite}.rev{animation-duration:32s;animation-direction:reverse}.slow{animation-duration:96s} @keyframes turn{to{transform:rotate(360deg)}}
 .pulse{animation:light 4s ease-in-out infinite alternate}@keyframes light{from{opacity:.4}to{opacity:1}}
 .draw{stroke-dasharray:1;animation:line 24s ease-in-out infinite}@keyframes line{0%,100%{stroke-dashoffset:1}17%,84%{stroke-dashoffset:0}}
 .machine{animation:machine 24s ease-in-out infinite}@keyframes machine{0%,4%,100%{opacity:.08;transform:scale(.78)}20%,49%,96%{opacity:1;transform:scale(1)}65%,83%{opacity:.12;transform:scale(.86)}}
 .name{animation:name 24s ease-in-out infinite}@keyframes name{0%,47%,79%,100%{opacity:1}61%,69%{opacity:.08}}
 .bot{animation:swarm 24s ease-in-out infinite;opacity:0}@keyframes swarm{0%,46%,99%,100%{opacity:0;transform:translate(0,0)}51%{opacity:1;transform:translate(0,0)}58%,90%{opacity:.95;transform:translate(var(--x),var(--y))}66%,72%{opacity:1;transform:translate(var(--u),var(--v))}79%,85%{opacity:0;transform:translate(var(--u),var(--v))}96%{opacity:.8;transform:translate(0,0)}}
 @media(prefers-reduced-motion:reduce){*{animation:none!important}}
</style><defs>
<radialGradient id="paper" cx="30%" cy="48%" r="80%"><stop stop-color="#222322"/><stop offset=".55" stop-color="#101418"/><stop offset="1" stop-color="#090c10"/></radialGradient>
<radialGradient id="halo"><stop stop-color="#ffd78c" stop-opacity=".53"/><stop offset="1" stop-color="#d29845" stop-opacity="0"/></radialGradient>
<linearGradient id="brass" x2=".8" y2="1"><stop stop-color="#926132"/><stop offset=".29" stop-color="#ffe2a0"/><stop offset=".62" stop-color="#af8045"/><stop offset="1" stop-color="#ffe6b8"/></linearGradient>
<pattern id="hatch" width="5" height="5" patternUnits="userSpaceOnUse"><path d="M0 5L5 0" stroke="#d0a962" stroke-width=".45" opacity=".22"/></pattern>
<path id="star" fill="#f1d194" stroke="none" d="M0-9 1.4-1.4 7 0 1.4 1.4 0 9-1.4 1.4-7 0-1.4-1.4Z"/>
<g id="corner" fill="none" stroke="#bf9d62"><path d="M0 54Q54 54 54 0M0 44Q44 44 44 0M0 20L20 0M0 29H29V0"/><use xlink:href="#star" x="13" y="13"/></g>
</defs>
<rect width="100%" height="100%" fill="url(#paper)"/><rect width="100%" height="100%" fill="url(#hatch)" opacity=".28"/>
<g stroke="#b48f59" fill="none"><rect x="9" y="9" width="1062" height="216"/><rect x="14" y="14" width="1052" height="206" stroke-width=".6"/></g>
<use xlink:href="#corner" transform="translate(14 14) scale(1 1)"/><use xlink:href="#corner" transform="translate(1066 14) scale(-1 1)"/><use xlink:href="#corner" transform="translate(14 220) scale(1 -1)"/><use xlink:href="#corner" transform="translate(1066 220) scale(-1 -1)"/>
<text x="456" y="52" class="label">CONTRIBUTIONS · ONE STAR PER ACTIVE DAY</text><g transform="translate(46 78)">STARS_HERE</g><g transform="translate(965 117)"><circle r="76" stroke="#bc9559" fill="none"/><circle r="65" stroke="#937344" fill="none"/><g class="spin" stroke="#ebc47d"><path d="M73 0L65 0M72.7 6.4L68.7 6M71.9 12.7L68 12M70.5 18.9L66.6 17.9M68.6 25L64.8 23.6M66.2 30.9L58.9 27.5M63.2 36.5L59.8 34.5M59.8 41.9L56.5 39.6M55.9 46.9L52.9 44.4M51.6 51.6L48.8 48.8M46.9 55.9L41.8 49.8M41.9 59.8L39.6 56.5M36.5 63.2L34.5 59.8M30.9 66.2L29.2 62.5M25 68.6L23.6 64.8M18.9 70.5L16.8 62.8M12.7 71.9L12 68M6.4 72.7L6 68.7M0 73L0 69M-6.4 72.7L-6 68.7M-12.7 71.9L-11.3 64M-18.9 70.5L-17.9 66.6M-25 68.6L-23.6 64.8M-30.9 66.2L-29.2 62.5M-36.5 63.2L-34.5 59.8M-41.9 59.8L-37.3 53.2M-46.9 55.9L-44.4 52.9M-51.6 51.6L-48.8 48.8M-55.9 46.9L-52.9 44.4M-59.8 41.9L-56.5 39.6M-63.2 36.5L-56.3 32.5M-66.2 30.9L-62.5 29.2M-68.6 25L-64.8 23.6M-70.5 18.9L-66.6 17.9M-71.9 12.7L-68 12M-72.7 6.4L-64.8 5.7M-73 0L-69 0M-72.7 -6.4L-68.7 -6M-71.9 -12.7L-68 -12M-70.5 -18.9L-66.6 -17.9M-68.6 -25L-61.1 -22.2M-66.2 -30.9L-62.5 -29.2M-63.2 -36.5L-59.8 -34.5M-59.8 -41.9L-56.5 -39.6M-55.9 -46.9L-52.9 -44.4M-51.6 -51.6L-46 -46M-46.9 -55.9L-44.4 -52.9M-41.9 -59.8L-39.6 -56.5M-36.5 -63.2L-34.5 -59.8M-30.9 -66.2L-29.2 -62.5M-25 -68.6L-22.2 -61.1M-18.9 -70.5L-17.9 -66.6M-12.7 -71.9L-12 -68M-6.4 -72.7L-6 -68.7M0 -73L0 -69M6.4 -72.7L5.7 -64.8M12.7 -71.9L12 -68M18.9 -70.5L17.9 -66.6M25 -68.6L23.6 -64.8M30.9 -66.2L29.2 -62.5M36.5 -63.2L32.5 -56.3M41.9 -59.8L39.6 -56.5M46.9 -55.9L44.4 -52.9M51.6 -51.6L48.8 -48.8M55.9 -46.9L52.9 -44.4M59.8 -41.9L53.2 -37.3M63.2 -36.5L59.8 -34.5M66.2 -30.9L62.5 -29.2M68.6 -25L64.8 -23.6M70.5 -18.9L66.6 -17.9M71.9 -12.7L64 -11.3M72.7 -6.4L68.7 -6"/><use xlink:href="#star" y="-70"/><use xlink:href="#star" y="70"/></g><circle r="54" fill="url(#halo)" opacity=".35"/><text y="9" x="-10" font-size="48">W</text><text y="26" x="13" font-size="44" style="fill:#d1a45e">A</text></g>
</svg>'''
(folder / 'stars.svg').write_text(plate.replace('STARS_HERE', '\n'.join(stars)), encoding='utf-8')
