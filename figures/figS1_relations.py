"""Supplementary Figure 1: every relation between the resources of the timeline, each origin on a circle of its own, as an
SVG and a PDF (183 mm wide, Arial).

The places are those of the dashboard's Network view, Circles by origin. As in Figure 1 a line has the colour of the
upper origin it joins; a directed relation between two toxicology or regulatory resources is bold, any other light. A
marker grows with the number of relations. A resource with at least NAMED relations has its name, outwards from its
circle and as far out as it takes to be clear of the other names and the markers; so has one that stands apart from the
circles, above or below it. The script says which name has no such place in the figure and is left out. The figure has no
key: its colours and shapes are those of the timeline.

    uv run --group figures python figures/figS1_relations.py [page]

The page is the dashboard built in build/site (fairtox site build/site), or the address given, such as that of the
published dashboard. Needs Google Chrome and Arial.
"""
import sys
from itertools import product
from math import hypot
from pathlib import Path
from textwrap import fill

import matplotlib
from matplotlib import font_manager
from matplotlib.collections import LineCollection
from matplotlib.figure import Figure
from matplotlib.transforms import Bbox
from playwright.sync_api import sync_playwright

OUT = Path(__file__).with_suffix('.pdf')
NAMED = 10
MARKER = {'standard': ('o', 1), 'database': ('s', .79), 'policy': ('D', .79), 'tool': ('^', 1.57)}   # of one area
VIEW = '''() => ({
    whole: state.pair.size === 3 && state.rel.size === RELS.length, colour: HUE,
    resources: cy.nodes().not('.off').map(n => ({...n.scratch('_home'), key: n.id(), name: n.data('name'), size: n.data('size'),
        relations: n.data('drawn'), origin: origin(byKey[n.id()].lane), kind: kind(byKey[n.id()]), apart: !shownLayout.big.has(n.id())})),
    relations: cy.edges().not('.off, .decl').map(e => [e.source().id(), e.target().id(), e.data('role')])})'''

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page()
    page.goto(sys.argv[1] if sys.argv[1:] else Path('build/site/index.html').resolve().as_uri(),
              wait_until='domcontentloaded')
    page.locator('label:has(#v-network)').click()   # the tab by its id, the same under each of its names
    page.wait_for_function('document.getElementById("net").dataset.nodes')   # the network is drawn
    page.select_option('#t-group', 'circles')
    view = page.evaluate(VIEW)
    browser.close()
if not view['whole']:
    sys.exit('the page does not draw every relation')
COLOUR, resources = view['colour'], view['resources']
ORIGINS, at = list(COLOUR), {r['key']: r for r in resources}   # the origins from the upper lane of the timeline down

W, SIDE, TOP = 183 / 25.4 * 72, 24, 16                         # pt: the width, and the margins for the names, below as at the sides
x0, y0, x1, y1 = (f(r[c] for r in resources) for f in (min, max) for c in 'xy')
scale = (W - 2 * SIDE) / (x1 - x0)
H = TOP + (y1 - y0) * scale + SIDE
for r in resources:
    r['x'], r['y'], r['radius'] = SIDE + (r['x'] - x0) * scale, H - TOP - (r['y'] - y0) * scale, r['size'] * .225

font_manager.findfont('Arial', fallback_to_default=False)      # stops here when Arial is missing
matplotlib.rcParams.update({'font.family': 'Arial', 'font.size': 5, 'pdf.fonttype': 42, 'svg.fonttype': 'none',
                            'svg.hashsalt': OUT.stem})
fig = Figure(figsize=(W / 72, H / 72), dpi=72)                 # one unit is one pt
ax = fig.add_axes([0, 0, 1, 1], xlim=(0, W), ylim=(0, H))
ax.axis('off')

ends = {True: [], False: []}
for source, target, label in view['relations']:
    pair = sorted((at[source], at[target]), key=lambda r: ORIGINS.index(r['origin']))
    ends[label != 'related_to' and pair[0]['origin'] in ('Toxicology', 'Regulatory')].append(pair)
for bold, width, alpha in (False, .25, .35), (True, .4, .85):
    ax.add_collection(LineCollection([[(r['x'], r['y']) for r in pair] for pair in ends[bold]], linewidths=width, alpha=alpha,
                                     colors=[COLOUR[pair[0]['origin']] for pair in ends[bold]]))

taken = []                                                     # the boxes of the markers, then also those of the names
for r in resources:
    marker, area = MARKER[r['kind']]
    ax.scatter(r['x'], r['y'], s=4 * area * r['radius'] ** 2, marker=marker, c=COLOUR[r['origin']], ec='white', lw=.4, zorder=3)
    taken.append(Bbox.from_extents(r['x'] - r['radius'], r['y'] - r['radius'], r['x'] + r['radius'], r['y'] + r['radius']))
for r in sorted((r for r in resources if r['relations'] >= NAMED or r['apart']), key=lambda r: len(r['name'])):   # short names first
    ways = [(0, 1), (0, -1)]                                   # above and below
    if not r['apart']:                                         # outwards from the middle of its circle
        circle = [o for o in resources if o['origin'] == r['origin'] and not o['apart']]
        dx, dy = (r[c] - sum(o[c] for o in circle) / len(circle) for c in 'xy')
        ways = [(dx / hypot(dx, dy), dy / hypot(dx, dy))]
    name = ax.text(0, 0, fill(r['name'], 16, break_long_words=False), zorder=4, bbox={'fc': 'white', 'ec': 'none', 'pad': .3, 'alpha': .8})
    for off, (dx, dy) in product(range(1, 60), ways):
        name.set(position=(r['x'] + dx * (r['radius'] + off), r['y'] + dy * (r['radius'] + off)),
                 ha='left' if dx > .35 else 'right' if dx < -.35 else 'center', va='bottom' if dy > .35 else 'top' if dy < -.35 else 'center')
        box = name.get_window_extent().padded(1)
        if fig.bbox.contains(*box.min) and fig.bbox.contains(*box.max) and not any(box.overlaps(other) for other in taken):
            taken.append(box)
            if off > 4:                                        # a thin line to a name that stands off its marker
                ax.plot(*zip((r['x'], r['y']), name.get_position()), color='#444444', lw=.25, zorder=2)
            break
    else:
        name.remove()
        print(f'::warning::no room for the name of {r["name"]}')   # shown with the run on GitHub

for suffix, date in ('.pdf', 'CreationDate'), ('.svg', 'Date'):   # no build time: the same data, the same files
    fig.savefig(OUT.with_suffix(suffix), metadata={date: None})
print(OUT, f'{H / 72 * 25.4:.0f} mm high:', len(resources), 'resources,', len(ax.texts), 'named,', len(ends[True]), 'bold and', len(ends[False]), 'light lines')
