"""Figure 3: the two drawings of the dashboard's Subdomain comparison, each an SVG and a PDF (183 mm wide, Arial):
fig3_subdomains_life_sciences, what the toxicology subdomains take from the life sciences, and
fig3_subdomains_toxicology, the relations between toxicology resources.

The places, the lines, the arcs and the names are those of the page, at one scale for both panels; only the names of the
groups are larger. The figure has no panel letters and no key: a thick line extends or profiles, a thin one implements, a
dotted one is related to; a dagger marks a resource that is no longer maintained; the colours are the origins of the
timeline. The script says which name reaches the arc of its group.

    uv run --group figures python figures/fig3_subdomains.py [page]

The page is the dashboard built in build/site (fairtox site build/site), or the address given, such as that of the
published dashboard. Needs Google Chrome and Arial.
"""
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

OUT = Path(__file__).with_suffix('')
PANELS = {'life_sciences': 'ring', 'toxicology': 'within'}      # the end of the file name: the view of the page
MM = 183                                                       # the width of both panels
STYLE = ('text{fill:#0b0b0b}.name{font-weight:700}.sub{font-weight:400}.bar{fill:none;stroke:#0b0b0b;stroke-width:1.2}'
         '.rel{fill:none;stroke-width:1.1;opacity:.55;stroke-linecap:round}.adds{stroke-width:3;opacity:.85}'
         '.kin{stroke-width:1.5;stroke-dasharray:1.5 2.8;stroke-linecap:butt;opacity:.8}')   # round dots make a PDF three times as large
# the drawing of the page with its dots and their names, which the page leaves to its network library
DRAWING = '''() => {
    const s = comparison.stage, deg = a => (a * 180 / Math.PI).toFixed(2), f = v => v.toFixed(2), keys = Object.keys(s.size);
    ctx.font = '13px Arial';
    let over = [];
    const dots = keys.map(k => `<circle cx="${f(s.at[k].x)}" cy="${f(s.at[k].y)}" r="5.5" fill="${HUE[origin(byKey[k].lane)]}" stroke="#ffffff" stroke-width="1.5"/>`);
    const names = keys.map(k => { const p = s.at[k], right = s.tag[k] === 'tagR', ls = s.lines(byKey[k]);
        const reach = Math.hypot(p.x, p.y) + 12 + Math.max(...ls.map(l => ctx.measureText(l).width));
        if (reach > s.RB - 4) over.push(byKey[k].name);
        return `<text transform="translate(${f(p.x)} ${f(p.y)}) rotate(${deg(s.turn[k])})" text-anchor="${right ? 'start' : 'end'}">${ls.map((l, i) =>
            `<tspan x="${right ? 12 : -12}" y="${f((i - (ls.length - 1) / 2) * 13 + 4.5)}">${esc(l)}</tspan>`).join('')}</text>`; });
    return {box: s.box, over, whole: state.rel.size === RELS.length && !state.fields.size && !state.sel, resources: keys.length, relations: s.take.length,
        drawing: s.under + dots.join('') + names.join('')}; }'''

with sync_playwright() as pw:
    browser = pw.chromium.launch(channel='chrome')
    page = browser.new_page(viewport={'width': 1400, 'height': 1000})   # wide enough for the circles
    page.goto(sys.argv[1] if sys.argv[1:] else Path('build/site/index.html').resolve().as_uri(),
              wait_until='domcontentloaded')
    page.evaluate('Object.assign(comparison.TITLE, {size: 16.8, line: 19})')   # the names of the groups, larger than on the page: 6.7 pt
    page.locator('label:has(#v-comparison)').click()
    page.wait_for_function('comparison.stage')                 # the view is drawn
    panels = {}
    for part, view in PANELS.items():
        page.click(f'#ways [data-v={view}]')
        panels[part] = panel = page.evaluate(DRAWING)
        if not panel['whole'] or not panel['relations']:
            sys.exit(f'the page does not draw the whole of panel {part}')
        for name in panel['over']:
            print(f'::warning::panel {part}: no room for the name of {name}')   # shown with the run on GitHub
    wide = max(p['box'][2] - p['box'][0] for p in panels.values()) + 8   # px of the page: one scale for both panels
    for part, panel in panels.items():
        x1, y1, x2, y2 = panel['box']
        x, y, high = (x1 + x2 - wide) / 2, y1 - 4, y2 - y1 + 8
        height = f'{high * MM / wide:.2f}mm'
        svg = OUT.with_name(f'{OUT.name}_{part}.svg')
        svg.write_text(f'<?xml version="1.0" encoding="UTF-8"?>\n<svg xmlns="http://www.w3.org/2000/svg" font-family="Arial, Helvetica, sans-serif" font-size="13" '
                       f'viewBox="{x:.2f} {y:.2f} {wide:.2f} {high:.2f}" width="{MM}mm" height="{height}"><style>{STYLE}</style>'
                       f'<rect x="{x:.2f}" y="{y:.2f}" width="{wide:.2f}" height="{high:.2f}" fill="#ffffff"/>{panel["drawing"]}</svg>\n', encoding='utf-8')
        page.goto(svg.resolve().as_uri())
        page.pdf(path=svg.with_suffix('.pdf'), width=f'{MM}mm', height=height, page_ranges='1')
        print(svg.with_suffix('.pdf'), height, 'high:', panel['resources'], 'resources,', panel['relations'], 'relations,',
              f'names of {13 * MM / wide / 25.4 * 72:.1f} pt')
    browser.close()
