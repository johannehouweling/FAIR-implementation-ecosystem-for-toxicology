"""Tests of fairtox.site: the dashboard, the published dataset and its terms."""
import csv
import hashlib
import io
import json
import pathlib
import re
import unittest
import warnings

from fairtox import fairsharing, model, site
from test_fairtox import TempDir, fixture


class SiteTest(TempDir):
    FILES = ('index.html', 'fair-tox-ecosystem.jsonld', 'resources.csv', 'relations.csv', 'terms.ttl', 'terms.jsonld',
             'context.jsonld', '.zenodo.json')

    def build(self, doc=None):
        doc = doc or fixture()
        doc['sources'] = {'manuscript': {'name': 'ELIXIR Toxicology Community paper, draft (8)'},
                          'previous': {'name': 'inventory'},
                          'inventory': {'name': 'repository list of example.org', 'resources': ['ctd']}}
        p = self.path('d.jsonld')
        model.save(doc, p)
        out = self.path('site')
        doc = fairsharing.enrich(model.load(p), fairsharing.read(None, None, offline=True))
        counts = site.build(doc, out, offline=True)
        return counts, {f: pathlib.Path(out, f).read_text(encoding='utf-8') for f in self.FILES}

    def test_page_facts_come_from_the_build(self):
        counts, text = self.build()
        html = text['index.html']
        meta = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))['meta']
        # the year of the FAIR principles is the model's rule for Builds on FAIR; the data licence is the dataset's
        self.assertEqual((meta.get('fairPublished'), (meta.get('license') or {}).get('name')),
                         (model.FAIR_PUBLISHED, model.LICENSE['name']))
        self.assertIn(str(model.FAIR_PUBLISHED), dict((f, d) for f, d, v in site.FIELDS)['buildsOnFair'])
        self.assertNotIn('FAIR principles, 2016', html)   # the marker is drawn from META.fairPublished
        # the FER typology view draws the model's principles, each named by the FSR types that enable it alone
        self.assertEqual({g: list(ps) for g, ps in meta['principles'].items()}, model.PRINCIPLES)
        self.assertEqual(meta['principles']['Findable']['F4'], ['Registry'])
        for code in ('const fair = META.fairPublished;', '`FAIR principles, ${fair}`',
                     "$('lic').innerHTML = link(META.license.url, META.license.name);",
                     'Object.entries(META.principles)', 'value="fer-typology"', '> FER typology</label>', 'id="alluvial"',
                     'value="relations"', '> Relations</label>', '> Show relations</label>', '<div id="net" ',
                     '> Lineage only</label>', '<details id="f-rel"', 'between(placed, true)', 'relOk(l.label)', '<details id="f-pair"', 'pairOk(l)', 'pair: new Set([0, 1, 2])', 'id="field-question"', 'function uses(', 'markovClustering(', 'rel: new Set(RELS)', "laneChoice('status', 'discontinued', svg)", 'grow(drawnBy, !restoring)', 'function nameBox(', '<option value="origin" selected>',
                     '<option value="circles">Circles by origin</option><option value="types">Circles by resource type</option></select>',
                     # the CiSE layout after the files it builds on
                     '<script src="cytoscape.min.js" defer></script>\n<script src="layout-base.js" defer></script>\n'
                     '<script src="avsdf-base.js" defer></script>\n<script src="cose-base.js" defer></script>\n'
                     '<script src="cytoscape-cise.js" defer></script>'):
            self.assertIn(code, html)

    def test_about_counts_each_resource_once_per_phase_and_subdomain(self):
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['tool'].update(decision='include', date='2000')
        doc['hasPart'].append({'key': 'schema', 'name': 'Schema', 'decision': 'include', 'date': '2001',
                               'origin': 'Life Sciences', 'fairsharingType': 'Standard: model/format'})
        ctd = by['ctd']   # two phases, two subdomains and two links, only one of them confirmed
        ctd['subdomains'] = ['nanotoxicology', 'toxicogenomics']
        ctd['fsrType'] = [model.FIP + 'Persistency-Policy']
        ctd['qualifiedRelation'] += [{'relation': '#tool', 'hadRole': 'extends', 'reviewedBy': 'AB'},
                                     {'relation': '#schema', 'hadRole': 'implements'}]
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#schema', 'hadRole': 'recommends'},
                                              {'relation': '#tool', 'hadRole': 'uses'}]
        by['exo']['qualifiedRelation'] = [{'relation': '#schema', 'hadRole': 'implements'}]   # exposome only
        a = site.about_counts(model.normalise(doc))
        self.assertEqual(a['types']['All resources'], [1, 1, 2, 4])
        self.assertEqual(a['types']['Standard'], [0, 1, 0, 1])
        self.assertEqual(len(a['spans']), 7)
        self.assertEqual([s for s in a['spans'] if s[1]], [[['Regulatory assessment'], ['oecd_gd']],
                                                           [['Data integration', 'Regulatory assessment'], ['ctd']]])
        for s in ctd['subdomains']:
            self.assertEqual(a['subdomains'][s], [0, 1, 1, 1])
        self.assertEqual(a['subdomains']['No subdomain assigned'], [0, 0, 1, 1])
        self.assertEqual(a['subdomains']['All resources'], [0, 1, 2, 2])
        self.assertEqual(a['subdomains']['Multiple subdomains'], [0, 1, 1, 1])
        self.assertEqual(a['links'], {'Data generation': [0, 0, 0, 0], 'Data integration': [1, 1, 1, 1],
                                      'Regulatory assessment': [2, 1, 1, 1], 'All phases': [2, 1, 1, 1]})
        self.assertEqual(a['lifeLinks']['implements'], [1, 1, 1, 0])
        self.assertEqual(a['lifeLinks']['extends'], [0, 0, 0, 0])  # the extension targets generic infrastructure

    def test_about_counts_the_relations_between_toxicology_resources_by_phase_and_subdomain(self):
        # every relation between two toxicology resources of the figure, of any label, in the cell of the earliest
        # phases of the two and in the cell of each pair of subdomains they have; a resource without a subdomain has
        # a row of its own, and a relation to generic infrastructure or to a resource that is not drawn is left out
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['tool'].update(decision='include', date='2000')
        doc['hasPart'].append({'key': 'gen', 'name': 'Gen', 'decision': 'include', 'date': '2001', 'origin': 'Toxicology',
                               'phase': 'Data generation', 'span': ['Data generation'], 'creatorType': ['Regulator'],
                               'subdomains': ['toxicogenomics'], 'fairsharingType': 'Standard: model/format',
                               'qualifiedRelation': [{'relation': '#ctd', 'hadRole': 'related_to'}]})
        by['ctd']['subdomains'] = ['nanotoxicology', 'toxicogenomics']
        by['ctd']['qualifiedRelation'] += [{'relation': '#tool', 'hadRole': 'extends'}]   # next to ctd implements exo
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#ctd', 'hadRole': 'recommends'}]
        a = site.about_counts(model.normalise(doc))['relations']
        up, across = [['ctd', 'gen']], [['ctd', 'oecd_gd']]
        self.assertEqual(a['phases'], [['Data generation', [[], up, []]], ['Data integration', [[], across]],
                                       ['Regulatory assessment', [[]]]])
        names = [s for s in model.SUBDOMAINS if s not in model.OUTSIDE_MANUSCRIPT_SCOPE] + ['No subdomain assigned']
        self.assertEqual([name for name, _ in a['subdomains']], names)
        cells = {(x, names[i + j]): cell for i, (x, row) in enumerate(a['subdomains']) for j, cell in enumerate(row) if cell}
        self.assertEqual(cells, {('nanotoxicology', 'toxicogenomics'): up, ('toxicogenomics', 'toxicogenomics'): up,
                                 ('nanotoxicology', 'No subdomain assigned'): across,
                                 ('toxicogenomics', 'No subdomain assigned'): across})

    def test_life_science_links_count_subjects_targets_and_relations_separately(self):
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        for key in ('schema', 'ontology'):
            doc['hasPart'].append({'key': key, 'name': key, 'decision': 'include', 'date': '2001',
                                   'origin': 'Life Sciences', 'fairsharingType': 'Standard: terminology artefact'})
        by['ctd']['fairsharingType'] = by['oecd_gd']['fairsharingType'] = 'Standard: terminology artefact'
        by['ctd']['qualifiedRelation'] = [{'relation': '#schema', 'hadRole': 'extends', 'reviewedBy': 'AB'},
                                          {'relation': '#ontology', 'hadRole': 'extends'}]
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#schema', 'hadRole': 'profiles'}]
        a = site.about_counts(model.normalise(doc))
        self.assertEqual(a['lifeLinks'], {'implements': [0, 0, 0, 0], 'extends': [1, 2, 2, 1],
                                          'profiles': [1, 1, 1, 0], 'All types': [2, 2, 3, 1]})
        self.assertEqual(a['links']['All phases'], [2, 2, 0, 2])

    def test_screening_counts_distinct_candidates(self):
        doc = model.normalise(fixture())
        by = {r['key']: r for r in doc['hasPart']}
        by['exo'].update(mentionedIn=['Whitepaper', 'INTOXICOM 1', 'INTOXICOM 2'], reviewedBy='AB')
        by['ctd'].update(mentionedIn=['FAIRSharing', 'INTOXICOM 4'], reviewedBy='CD')
        by['parc']['mentionedIn'] = ['INTOXICOM 2']
        by['tool']['mentionedIn'] = ['INTOXICOM 3']
        by['ctd']['qualifiedRelation'].append({'relation': by['tool']['@id'], 'reviewedBy': 'AB', 'hadRole': 'uses'})
        by['oecd_gd']['declared-by'] = by['parc']['@id']
        by['exo']['declaredIn'] = [by['oecd_gd']['@id']]
        doc['sources'] = {'fip': {'oecd_gd': {'nanopub': 'https://example.org/fip'}}}
        a = site.about_counts(doc)
        counts = {name: counts for name, url, counts in a['screening']['sources']}
        self.assertEqual(counts[site.label(by['oecd_gd'])], [2, 1, 1, 0])
        self.assertEqual(counts['ELIXIR Toxicology Community white paper'], [1, 1, 0, 0])
        self.assertEqual([counts.get(f'INTOXICOM workshop {n} report') for n in range(1, 6)],
                         [[1, 1, 0, 0], [2, 1, 1, 0], [1, 0, 0, 1], None, [0, 0, 0, 0]])   # 4 has no DOI
        self.assertEqual(counts['FAIRsharing community report'], [1, 1, 0, 0])
        self.assertEqual(a['screening']['total'], [5, 3, 1, 1])

    def test_about_is_independent_of_record_and_annotation_order(self):
        doc = model.normalise(fixture())
        by = {r['key']: r for r in doc['hasPart']}
        doc['sources'] = {'fip': {k: {'nanopub': 'https://example.org/' + k} for k in ('oecd_gd', 'exo')}}
        by['ctd']['subdomains'] = ['nanotoxicology', 'toxicogenomics']
        by['ctd']['mentionedIn'] = ['INTOXICOM 2', 'INTOXICOM 1']
        by['ctd']['qualifiedRelation'].append({'relation': by['oecd_gd']['@id'], 'hadRole': 'uses'})
        original = json.dumps(site.about_counts(doc))
        doc['hasPart'].reverse()
        doc['sources']['fip'] = dict(reversed(doc['sources']['fip'].items()))
        for field in ('span', 'subdomains', 'mentionedIn', 'qualifiedRelation'):
            by['ctd'][field].reverse()
        self.assertEqual(json.dumps(site.about_counts(doc)), original)

    def test_about_shows_the_unfiltered_counts_on_a_narrow_screen(self):
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        self.build()
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True, viewport={'width': 320, 'height': 800})
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#resources')
            self.assertEqual(page.locator('#source-rows tr').count(), 0)
            self.assertEqual(page.locator('#tbody tr').count(), 3)
            page.locator('#q').fill('ontology')
            page.locator('label:has(#v-about)').click()
            self.assertTrue(page.locator('#q').is_hidden())
            source_count = int(page.locator('#source-rows tr:last-child td').first.inner_text())
            self.assertEqual(page.locator('#domain-counts tfoot td').all_inner_texts(), ['0', '1', '2', '2'])
            self.assertEqual(page.locator('#venn .region').evaluate_all('labels => labels.map(t => t.firstChild.data)'), ['0', '0', '1', '0', '0', '1', '0'])
            self.assertTrue(page.locator('#meta').is_hidden())
            self.assertTrue(page.locator('#venn .region').first.evaluate('t => t.classList.contains("empty")'))
            self.assertEqual(page.locator('#about p [id$="-count"]').count(), 0)
            self.assertEqual(page.locator('#about table').count(), 7)
            self.assertEqual(page.locator('#phase-relations td.zero').count(), 6)   # no relation between two toxicology
            self.assertEqual(page.locator('#rollup .tie').count(), 0)               # resources yet: no cell, no line
            self.assertEqual(page.locator('#rollup').evaluate(   # the diagram's text: one size, 8 px or more, none cut off
                '''svg => { const texts = [...svg.querySelectorAll('text')], size = t => parseFloat(getComputedStyle(t).fontSize);
                const box = svg.getBoundingClientRect(), rects = texts.map(t => t.getBoundingClientRect());
                return [new Set(texts.map(size)).size, Math.min(...texts.map(size)) * svg.getScreenCTM().a >= 8,
                  rects.every(r => r.left >= box.left && r.right <= box.right && r.top >= box.top && r.bottom <= box.bottom)]; }'''),
                [1, True, True])
            self.assertTrue(page.locator('#about table').evaluate_all(
                'tables => tables.every(t => t.scrollWidth <= t.parentElement.clientWidth)'))
            self.assertTrue(page.locator('#domain-counts').evaluate('t => t.scrollWidth <= t.parentElement.clientWidth'))
            page.locator('#about .views a', has_text='Resources').click()   # the views named in About open
            self.assertEqual(page.locator('#q').input_value(), 'ontology')
            self.assertEqual(page.locator('#tbody tr').count(), 1)
            page.locator('label:has(#v-about)').click()
            self.assertEqual(page.locator('#venn .region').count(), 7)
            # Rebuild with an extra resource and relation. Every table and the diagram must reflect the new data.
            doc = fixture()
            doc['hasPart'].append({'key': 's', 'name': 'Standard', 'decision': 'include', 'date': '2002',
                                   'origin': 'Generic', 'fairsharingType': 'Standard: model/format', 'manuscript': 'named'})
            ctd = next(r for r in doc['hasPart'] if r['key'] == 'ctd')
            ctd.update(phase='Data generation', span=['Data generation'], subdomains=['nanotoxicology'],
                       qualifiedRelation=[{'relation': '#s', 'hadRole': 'implements', 'evidence': 'curator',
                                           'reviewedBy': 'AB'}])
            oecd = next(r for r in doc['hasPart'] if r['key'] == 'oecd_gd')   # and a relation between two subdomains
            oecd.update(subdomains=['toxicogenomics'],
                        qualifiedRelation=[{'relation': '#ctd', 'hadRole': 'recommends', 'evidence': 'curator'}])
            self.build(doc)
            page.goto('about:blank')
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#subdomain-glossary')
            self.assertTrue(page.locator('#subdomain-glossary').is_visible())
            self.assertEqual(int(page.locator('#source-rows tr:last-child td').first.inner_text()), source_count + 1)
            self.assertEqual(page.locator('#screening tfoot td').all_inner_texts(), ['6', '4', '1', '1'])
            self.assertEqual(page.locator('#type-counts tfoot td').all_inner_texts(), ['1', '0', '2', '3'])
            self.assertEqual(page.locator('#domain-counts tfoot td').all_inner_texts(), ['1', '0', '1', '2'])
            self.assertEqual(page.locator('#link-counts thead tr:nth-child(2) th').all_inner_texts(),
                             ['Generic', 'Life sciences', 'Either, n (%)'])
            self.assertEqual(page.locator('#link-counts tfoot td').all_inner_texts(), ['2', '1', '0', '1 (50.0%)'])
            self.assertEqual(page.locator('#life-links tfoot td').all_inner_texts(), ['0', '0', '0', '0'])
            self.assertFalse(page.locator('#venn .region').first.evaluate('t => t.classList.contains("empty")'))
            self.assertEqual(page.locator('#venn .region').first.evaluate('t => t.firstChild.data'), '1')
            self.assertIn(ctd['name'], page.locator('#venn .combo').first.get_attribute('aria-label'))
            page.locator('#venn .combo').first.hover()
            self.assertIn(ctd['name'], page.locator('#tip').inner_text())
            self.assertEqual(page.locator('#venn .phase.on').count(), 1)
            # the relation between the two toxicology resources: in the cell of their phases, in the cell of their
            # subdomains, and as the one line of the diagram, which lists it
            self.assertEqual(page.locator('#phase-relations tbody tr').first.locator('td').all_inner_texts(), ['0', '0', '1'])
            self.assertEqual(page.locator('#subdomain-relations tbody tr').nth(1).locator('td').all_inner_texts(),
                             ['', '0', '1', '0', '0', '0'])
            self.assertEqual(page.locator('#rollup circle.field').count(), len(model.SUBDOMAINS) - len(model.OUTSIDE_MANUSCRIPT_SCOPE))
            tie = page.locator('#rollup .tie')
            self.assertEqual(tie.get_attribute('aria-label'),
                             f"Nanotoxicology and toxicogenomics: 1 relation. {ctd['name']} – {oecd['name']}")
            tie.hover()
            self.assertIn(f"{ctd['name']} – {oecd['name']}", page.locator('#tip').inner_text())
            self.assertEqual(page.locator('#glossary [data-field="registry"]').count(), len(model.REGISTRIES))
            self.assertTrue(page.locator('#glossary dt a').evaluate_all(   # each term has its entry in the dictionary
                "as => as.every(a => document.getElementById('dict').contains(document.getElementById(a.hash.slice(1))))"))
            for field, vocab in (('phase', model.PHASES), ('subdomains', model.SUBDOMAINS), ('origin', model.ORIGIN),
                                 ('hadRole', model.RELATIONS)):
                self.assertEqual({model.concept(field, v) for v in vocab},
                                 set(page.locator(f'#glossary [data-field="{field}"] a').all_text_contents()))
            browser.close()

    def test_the_page_counts_principles_as_the_figure_script_does(self):
        # run in a browser: the FER typology view of the page counts what figures/fig2_fers.py counts, the resources
        # the figure draws (model.in_figure) under each principle of theirs, by origin
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['exo']['fsrType'], by['ctd']['fsrType'] = [model.FIP + 'Structured-vocabulary'], [model.FIP + 'Persistency-Policy']
        self.build(doc)
        drawn = [r for r in model.normalise(doc)['hasPart'] if model.in_figure(r)]   # ctd; not exo, exposome only
        want = {p: {o: sum(p in r.get('principles', []) and r['origin'] == o for r in drawn) for o in model.ORIGIN}
                for p in model.PRINCIPLE_ORDER}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True)   # the page links FAIRsharing's attribution image: no request
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#fer-typology')
            got = page.evaluate('Object.fromEntries(Object.keys(ENABLED_BY).map(p => '
                                '[p, Object.fromEntries(ORIGINS.map(o => [o, enablers(p, o).length]))]))')
            browser.close()
        self.assertEqual(got, want)
        self.assertEqual(want['F4']['Toxicology'], 1)

    def test_the_build_ships_cytoscape_as_released(self):
        # dist/cytoscape.min.js of cytoscape 3.35.0 as the npm registry publishes it (MIT), which draws the Network
        # view: a newer release replaces the file and this checksum together
        self.build()
        lib = pathlib.Path(self.path('site'), 'cytoscape.min.js').read_bytes()
        self.assertEqual(hashlib.sha256(lib).hexdigest(),
                         '71fa9ebec21a7ca2c40cff6aacc30d1f6464e363662ad4b2c197e1adc770cd94')
        # its CiSE layout, cytoscape-cise 2.0.1, and the files it needs, as the npm registry publishes them (MIT), with
        # their licences, which the files themselves do not carry
        for name, sha in (('layout-base.js', 'ec15ab5df9af3f20708f4faab994accf91cda71848cd5bb10a23432cc50b6745'),       # 2.0.1
                          ('avsdf-base.js', '209638822c9ce644aae2c22b779cec446f0bc5e3114ad7ececc126a76b4372f9'),       # 1.0.0
                          ('cose-base.js', '7cae9509bd36235a63a85e71c8d9fa2cd0bc1d0c1ecc5b5a737976f39d040ddf'),        # 2.2.0
                          ('cytoscape-cise.js', '4d29ba35704e548e733225c6326ec464bc2778c6561e0685c8d4ce3e18095f6f')):  # 2.0.1
            self.assertEqual(hashlib.sha256(pathlib.Path(self.path('site'), name).read_bytes()).hexdigest(), sha, name)
        notices = pathlib.Path(self.path('site'), 'cytoscape-cise-licences.txt').read_text(encoding='utf-8')
        self.assertEqual(notices.count('Permission is hereby granted, free of charge'), 4)

    def test_the_network_draws_the_relations_between_the_resources_of_the_figure(self):
        # run in a browser: the Network view draws each relation whose two resources the figure draws
        # (model.in_figure) and no other, with the Cytoscape.js the build ships, and places the resources alike
        # whatever the width of the window; a resource that is dragged takes its neighbour along and both come back
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        next(r for r in doc['hasPart'] if r['key'] == 'oecd_gd')['qualifiedRelation'] = [
            {'relation': '#ctd', 'hadRole': 'recommends', 'evidence': 'curator'}]
        self.build(doc)
        doc = model.normalise(doc)
        drawn = {r['key'] for r in doc['hasPart'] if model.in_figure(r)}   # ctd and oecd_gd; not exo, exposome only
        want = sorted([x['target'], x['subject']] for x in model.relation_rows(doc)
                      if {x['target'], x['subject']} <= drawn)
        self.assertEqual(want, [['ctd', 'oecd_gd']])                        # ctd implements exo stays out
        address = pathlib.Path(self.path('site'), 'index.html').as_uri() + '#relations'
        got = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            for width in (1440, 800):
                page = browser.new_page(offline=True, viewport={'width': width, 'height': 900})
                page.goto(address)
                page.wait_for_function('cy && cy.nodes().length')
                got.append(page.evaluate(
                    '({version: cytoscape.version, at: cy.nodes().map(n => [n.id(), n.position()]), lines: '
                    'cy.edges(":visible").map(e => [e.data("source"), e.data("target")]).sort()})'))
            row = page.evaluate("['ctd', 'oecd_gd'].map(k => where('origin', false).at[k].x)")
            places = 'cy.nodes().map(n => [n.id(), Math.round(n.position().x), Math.round(n.position().y)])'
            box = page.locator('#net').bounding_box()
            dot = page.evaluate('cy.nodes()[0].renderedPosition()')
            x, y = box['x'] + dot['x'], box['y'] + dot['y']
            before = page.evaluate(places)
            page.mouse.move(x, y)
            page.mouse.down()
            page.mouse.move(x + 60, y + 40, steps=6)
            dragged = page.evaluate(places)
            page.mouse.up()
            page.wait_for_timeout(2500)
            after, selected = page.evaluate(places), page.evaluate('state.sel')
            browser.close()
        self.assertEqual((got[0]['version'], got[0]['lines']), ('3.35.0', want))
        self.assertEqual(got[0]['at'], got[1]['at'])
        self.assertLess(*row)   # grouped by infrastructure, the toxicology resource lies left of the regulatory one
        self.assertTrue(all(a[1:] != b[1:] for a, b in zip(before, dragged)), (before, dragged))   # both moved
        self.assertEqual((after, selected), (before, None))                                       # and are back; no click

    def test_the_circle_views_are_the_same_at_every_visit(self):
        # run in a browser: the circle views, laid out by CiSE, place the resources shown
        # the same at a second visit, whichever was chosen first, lay them out again when a filter shows more, without
        # an error, and say so
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['tool'].update(decision='include', date='2000')
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#ctd', 'hadRole': 'recommends', 'evidence': 'curator'}]
        by['ctd']['qualifiedRelation'] = [{'relation': '#tool', 'hadRole': 'implements', 'evidence': 'curator'}]
        pairs = {tuple(sorted((i, j))) for i in range(24) for j in ((i * 5 + 2) % 24, (i * 7 + 3) % 24) if j != i}
        for i in range(24):   # 24 more, generic and life science standards and databases, each related to some others
            doc['hasPart'].append({'key': f'r{i:02}', 'name': f'Resource {i}', 'decision': 'include', 'date': str(2001 + i % 20),
                                   'origin': ('Life Sciences', 'Generic')[i % 2],
                                   'fairsharingType': ('Standard: model/format', 'Database: repository')[i % 3 // 2],
                                   'qualifiedRelation': [{'relation': f'#r{b:02}', 'hadRole': 'related_to', 'evidence': 'curator'}
                                                         for a, b in sorted(pairs) if a == i] +
                                   ([{'relation': '#ctd', 'hadRole': 'related_to', 'evidence': 'curator'}] if i < 10 else [])})
        self.build(doc)
        address = pathlib.Path(self.path('site'), 'index.html').as_uri() + '#relations'
        homes = "() => cy.nodes(':visible').map(n => [n.id(), Math.round(n.scratch('_home').x), Math.round(n.scratch('_home').y)]).sort()"
        # a line within a circle is faint (within), in the circle views only
        within = ("() => [cy.edges('.within').length, cy.edges(':visible').not('.decl')"
                  ".filter(e => origin(byKey[e.data('source')].lane) === origin(byKey[e.data('target')].lane)).length]")
        got, errors, faint = [], [], {}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            for order in (('circles', 'types'), ('types', 'circles')):
                page = browser.new_page(offline=True, viewport={'width': 1200, 'height': 900})
                page.on('pageerror', lambda e: errors.append(str(e)))
                page.goto(address)
                page.wait_for_function('cy && cy.nodes().length')
                seen = {}
                for g in order:
                    page.evaluate('() => { state.pair = new Set([0, 1]); render(); }')   # no relation between two generic
                    page.select_option('#t-group', g)                                     # or life science resources
                    seen[g] = page.evaluate(homes)
                    # the relations between two generic or life science resources too, which the view leaves out on opening
                    page.evaluate('() => { state.pair = new Set([0, 1, 2]); render(); }')
                    seen[g + ', every relation'] = page.evaluate(homes)
                    faint[g] = page.evaluate(within)
                got.append(seen)
                note = page.evaluate("$('net-how').parentElement.textContent")
                page.select_option('#t-group', 'origin')
                faint['origin'] = page.evaluate(within)
            browser.close()
        self.assertEqual(errors, [])
        self.assertEqual(got[0], got[1])
        self.assertEqual(faint['circles'][0], faint['circles'][1])          # within an origin's circle
        self.assertGreater(faint['circles'][0], 0)
        self.assertEqual(faint['origin'][0], 0)                              # none outside the circle views
        opening, every = got[0]['circles'], got[0]['circles, every relation']
        self.assertEqual([k for k, *_ in opening], ['ctd', 'oecd_gd'] + [f'r{i:02}' for i in range(10)] + ['tool'])
        self.assertEqual([k for k, *_ in every], ['ctd', 'oecd_gd'] + [f'r{i:02}' for i in range(24)] + ['tool'])
        self.assertNotEqual(opening, [x for x in every if x[0] in {k for k, *_ in opening}])   # laid out again
        self.assertTrue(note.startswith('Each circle represents a resource origin (generic, life sciences, toxicology or regulatory), shape indicates resource type'))

    def test_the_timeline_draws_the_relations_between_toxicology_resources_darker(self):
        # run in a browser: on screen a relation between two toxicology resources (own) is as dark as a line lit by a
        # selection, one that reaches generic or life science infrastructure stays light, and the print figure draws
        # all alike
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['tool'].update(decision='include', date='2000')
        by['ctd']['qualifiedRelation'] = [{'relation': '#tool', 'hadRole': 'implements', 'evidence': 'curator'}]
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#ctd', 'hadRole': 'recommends', 'evidence': 'curator'}]
        self.build(doc)
        opacity = "s => getComputedStyle(document.querySelector(s)).strokeOpacity"
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True, viewport={'width': 1440, 'height': 900})
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri())
            page.wait_for_function('document.querySelector("#fig g.edge")')
            own = page.evaluate("[...document.querySelectorAll('#fig g.edge.own')].map(g => [g.dataset.src, g.dataset.dst].sort())")
            other = page.evaluate("[...document.querySelectorAll('#fig g.edge:not(.own)')].map(g => [g.dataset.src, g.dataset.dst].sort())")
            seen = [page.evaluate(opacity, '#fig g.edge.own path'), page.evaluate(opacity, '#fig g.edge:not(.own) path'),
                    page.evaluate("publicationSVG().includes('edge own')")]
            browser.close()
        self.assertEqual((own, other), ([['ctd', 'oecd_gd']], [['ctd', 'tool']]))
        self.assertEqual(seen, ['1', '0.45', False])

    def test_fields_light_what_they_use_side_by_side_and_escape_returns_to_the_whole_timeline(self):
        # run in a browser: the address #nanotoxicology chooses that field above the timeline; its resource is lit and
        # named, and the table under the timeline names it. A click on a second field adds it, to the address and as a
        # column of its own, which the address opens again; a click on the first leaves it; Escape returns to the whole
        # timeline. The fields hold in the Relations view, which
        # lights their resources, and in the FER typology, which counts theirs alone; a type chosen in the key narrows
        # the timeline and the table within them. The buttons and the Subdomains list are one choice; the subdomains the
        # figure leaves out have no button, but the list and the address choose them. A field leaves out the relations
        # between two generic or life science resources until no field is chosen. A selected resource lights itself and
        # its neighbours, its relations drawn in full, the others leave no trace, and the overview keeps every name
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['exo']['subdomains'], by['ctd']['subdomains'] = ['nanotoxicology'], ['toxicogenomics']
        self.build(doc)
        keys = '[...document.querySelectorAll("#fig .node%s")].map(g => g.dataset.key).sort()'
        seen = """() => ({chosen: [...document.querySelectorAll('#field-buttons [aria-pressed=true]')].map(b => b.textContent),
          hash: location.hash, columns: [...document.querySelectorAll('#field-uses section')].map(s => [s.querySelector('h4').textContent,
          [...new Set([...s.querySelectorAll('a[data-key]')].map(b => b.dataset.key))].sort()])})"""
        got = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True, viewport={'width': 1440, 'height': 900})
            address = pathlib.Path(self.path('site'), 'index.html').as_uri()
            page.goto(address + '#nanotoxicology')
            page.wait_for_function('document.querySelector("#fig .node")')
            drawn, lit, named = (page.evaluate(keys % s) for s in ('', ':not(.dim)', '.named'))
            pairs = [page.evaluate('[...state.pair].sort()')]
            got.append(page.evaluate(seen))
            page.click('#field-buttons [data-field="toxicogenomics"]')
            got.append(page.evaluate(seen) | {'lit': page.evaluate(keys % ':not(.dim)')})
            ticked = "[...document.querySelectorAll('#f-sub input:checked')].map(i => i.parentNode.dataset.value)"
            shared = [page.evaluate(ticked)]
            page.reload()
            page.wait_for_function('document.querySelector("#fig .node")')
            got.append(page.evaluate(seen))
            page.click('#view label:has-text("Relations")')
            page.wait_for_function('cy && cy.nodes(".lit").length')
            across = [page.evaluate("cy.nodes('.lit').map(n => n.id()).sort()")]
            page.click('#view label:has-text("FER typology")')
            across += [page.evaluate('NODES.filter(counted).map(n => n.key).sort()'), page.locator('#field-question').is_visible()]
            page.click('#view label:has-text("Timeline")')
            database = '#fig .lane-choice[data-kind="type"][data-name="database"]'
            page.click(database)
            across.append([page.evaluate(keys % ':not(.dim)'), page.evaluate(
                "[...document.querySelectorAll('#field-uses section')].map(s => [...s.querySelectorAll('a[data-key]')].map(a => a.dataset.key))")])
            page.click(database)
            page.click('#field-buttons [data-field="nanotoxicology"]')
            got.append(page.evaluate(seen))
            page.click('#field-buttons [data-field="toxicogenomics"]')   # no field left: all three again
            pairs.append(page.evaluate('[...state.pair].sort()'))
            page.click('#field-buttons [data-field="toxicogenomics"]')
            page.keyboard.press('Escape')
            pairs.append(page.evaluate('[...state.pair].sort()'))
            after, hidden = page.evaluate(keys % ''), page.locator('#field-uses').is_hidden()
            page.evaluate("select('ctd')")
            selected = [page.evaluate(keys % s) for s in ('.dim', '.named')] + [page.evaluate("document.querySelectorAll('#fig g.edge.full').length"),
                                                                             page.evaluate("[...document.querySelectorAll('#fig .edge')].filter(g => g.style.opacity === '0.05').length")]
            page.evaluate('closePanel()')
            page.click('#more-b')
            page.click('#f-sub > summary')
            page.click('#f-sub [data-value="toxicogenomics"] input')   # the list chooses as the button does
            shared.append(page.evaluate(seen)['chosen'])
            page.keyboard.press('Escape')
            page.goto(address + '#exposome')   # no button, but the address and the list choose it
            page.wait_for_function('document.querySelector("#fig .node")')
            buttons = page.evaluate("[...document.querySelectorAll('#field-buttons button')].map(b => b.dataset.field)")
            shared.append(page.evaluate(ticked))
            browser.close()
        self.assertEqual((drawn, lit, named), (['ctd', 'exo', 'oecd_gd'], ['exo'], ['exo']))
        both = {'chosen': ['Nanotoxicology', 'Toxicogenomics'], 'hash': '#nanotoxicology+toxicogenomics',
                'columns': [['Nanotoxicology', ['exo']], ['Toxicogenomics', ['ctd']]]}
        self.assertEqual(got, [{'chosen': ['Nanotoxicology'], 'hash': '#nanotoxicology', 'columns': [['Nanotoxicology', ['exo']]]},
                               both | {'lit': ['ctd', 'exo']}, both,
                               {'chosen': ['Toxicogenomics'], 'hash': '#toxicogenomics', 'columns': [['Toxicogenomics', ['ctd']]]}])
        self.assertEqual((after, hidden), (['ctd', 'exo', 'oecd_gd'], True))
        self.assertEqual(len(buttons), len(model.SUBDOMAINS) - len(model.OUTSIDE_MANUSCRIPT_SCOPE))
        self.assertFalse(set(buttons) & set(model.OUTSIDE_MANUSCRIPT_SCOPE))
        self.assertEqual(shared, [['nanotoxicology', 'toxicogenomics'], ['Toxicogenomics'], ['exposome']])
        self.assertEqual(pairs, [[0, 1], [0, 1, 2], [0, 1, 2]])
        self.assertEqual(selected, [['oecd_gd'], ['ctd', 'exo', 'oecd_gd'], 1, 0])
        self.assertEqual(across, [['ctd', 'exo'], ['ctd', 'exo'], True, [['ctd'], [[], ['ctd']]]])

    def test_public_build_holds_included_resources_only(self):
        doc = fixture()
        doc['hasPart'][0]['mentionedIn'] = ['Whitepaper']           # a curation field
        counts, text = self.build(doc)
        self.assertEqual(counts, (3, 1))
        words = ('manuscript', 'draft', 'undecided', 'screened', 'PARC', 'A FAIR tool', 'Whitepaper', 'example.org')
        for name, t in text.items():
            # the page links the inclusion and exclusion criteria by name; no file holds the exclusion reasons
            for word in words + (('exclusionReason',) if name == 'index.html' else ('exclusion',)):
                self.assertNotIn(word.lower(), t.lower(), name)
        html = text['index.html']
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        included = {'exo', 'ctd', 'oecd_gd'}
        self.assertEqual({x['key'] for x in data['nodes']}, included)
        self.assertEqual({x['src'] for x in data['links']}, {'exo'})
        self.assertEqual(set(data['meta']['sources']), {'fairsharing', 'fip'})
        about = data['meta']['about']
        self.assertEqual(about['screening']['total'], [5, 3, 1, 1])
        self.assertNotIn('reviewedBy', html)
        self.assertEqual(data['meta']['lanes'], model.FIGURE_LANES)
        schema = json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(schema['@type'], 'Dataset')
        self.assertIn('fairsharing-attribution.svg', html)
        self.assertIn('Contains information from <a href="https://fairsharing.org"><img', html)
        self.assertIn('alt="FAIRsharing"', html)
        self.assertIn(site.PUBLIC_REPO, html)                      # the source repository is private
        self.assertNotIn(site.REPO, html.replace(site.CRITERIA, ''))   # the criteria are the one link to the source
        dataset = json.loads(text['fair-tox-ecosystem.jsonld'])
        self.assertEqual(dataset['@context'], model.CONTEXT)
        self.assertEqual({r['key'] for r in dataset['hasPart']}, included)
        rows = {r['key']: r for r in csv.DictReader(io.StringIO(text['resources.csv']))}
        self.assertEqual(set(rows), included)
        self.assertEqual((rows['exo']['identifier'], rows['exo']['date'], rows['exo']['dateBasis']),
                         ('https://doi.org/10.25504/FAIRsharing.6hna78', '2012-01', 'publication'))
        self.assertEqual([(r['subject'], r['hadRole'], r['target']) for r in csv.DictReader(io.StringIO(text['relations.csv']))],
                         [('ctd', 'implements', 'exo')])

    def test_lanes_by_phase_or_by_creator(self):
        doc = fixture()
        next(r for r in doc['hasPart'] if r['key'] == 'tool')['decision'] = 'include'
        next(r for r in doc['hasPart'] if r['key'] == 'oecd_gd')['qualifiedRelation'] = [
            {'relation': '#tool', 'hadRole': 'implements', 'evidence': 'curator'}]     # builds on a FAIR resource
        _, text = self.build(doc=doc)
        html = text['index.html']
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        nodes = {n['key']: n for n in data['nodes']}
        self.assertEqual({k: (n['lane'], n['creatorLane'], n['buildsOnFair']) for k, n in nodes.items()}, {
            'exo': ('Data integration', 'Made by in silico research', False),
            'ctd': ('Data integration', 'Made jointly', False),
            'oecd_gd': ('Regulatory assessment', 'Made by regulators', True),
            'tool': ('Generic infrastructure', 'Generic infrastructure', False)})
        self.assertEqual((nodes['ctd']['phase'], nodes['ctd']['creatorType']),
                         ('Data integration', ['Wet-lab research', 'In silico research']))
        self.assertEqual((nodes['tool']['phase'], nodes['tool']['creatorType']), ('', []))
        self.assertEqual(data['meta']['creatorLanes'], list(model.CREATOR_LANE_DEF))
        self.assertEqual(data['meta']['creatorLaneDef'], model.CREATOR_LANE_DEF)
        self.assertLessEqual({'phase', 'creatorType', 'creatorLane'}, set(data['meta']['vocab']))
        rows = {r['key']: r for r in csv.DictReader(io.StringIO(text['resources.csv']))}
        self.assertEqual((rows['ctd']['creatorType'], rows['oecd_gd']['buildsOnFair'], rows['ctd']['buildsOnFair']),
                         ('Wet-lab research; In silico research', 'True', 'False'))
        # the two-option layout toggle and the creator lanes; building on FAIR is in the details, no label in italics
        self.assertIn('<fieldset id="f-mode" class="mode"><legend class="sr">Toxicology lanes by</legend>', html)
        self.assertEqual(len(re.findall(r'<input type="radio" name="mode"', html)), 2)
        for name in ('checked> Phase</label>', 'Creator', *model.CREATOR_LANE_DEF):
            self.assertIn(name, html)
        self.assertRegex(html, r'const builds = n => n\.buildsOnFair\b')
        self.assertIn("row('Builds on FAIR', builds(n) && 'Yes')", html)
        for gone in ('slant', 'label: toxicology resource building on FAIR', 'Its label is in italics'):
            self.assertNotIn(gone, html)
        for name, t in text.items():   # no single stakeholder field is left, and no "intended use" or "main use"
            self.assertNotRegex(t, r'(?i)\bstakeholder\b|intended use|main use', name)
            self.assertNotIn('Toxicology building on FAIR', t, name)

    def test_collection_switch_hides_collection_members_the_manuscript_does_not_name(self):
        doc = model.normalise(fixture())                          # members: exo, named in the manuscript, and newtox
        fairsharing.curate(doc, fairsharing.read(None, None, offline=True))
        next(r for r in doc['hasPart'] if r['key'] == 'newtox')['decision'] = 'include'
        html = self.build(doc=doc)[1]['index.html']
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        nodes = {n['key']: n for n in data['nodes']}
        self.assertEqual({k for k, n in nodes.items() if n['fromCollection']}, {'newtox'})
        self.assertEqual(nodes['newtox']['sources'], [site.COLLECTION])   # its only source; exo is also curated
        self.assertEqual(nodes['exo']['sources'], [site.COLLECTION, nodes['oecd_gd']['label'], 'Domain experts'])
        self.assertIn("(!state.src.size || n.sources.some(s => state.src.has(s)))", html)

    def test_source_filter_offers_the_sources_about_counts(self):
        doc = model.normalise(fixture())
        next(r for r in doc['hasPart'] if r['key'] == 'ctd')['mentionedIn'] = ['Whitepaper', 'INTOXICOM 4']   # 4: no DOI
        html = self.build(doc=doc)[1]['index.html']
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        about = {name: counts[1] for name, _, counts in data['meta']['about']['screening']['sources']}   # included
        self.assertEqual(data['meta']['sourceList'], [s for s, n in about.items() if n])
        self.assertIn('ELIXIR Toxicology Community white paper', data['meta']['sourceList'])
        self.assertLessEqual({s for n in data['nodes'] for s in n['sources']}, set(about))
        self.assertEqual({s: sum(s in n['sources'] for n in data['nodes']) for s in about}, about)

    def test_resources_outside_the_manuscript_scope_are_listed_but_not_drawn(self):
        html = self.build()[1]['index.html']
        data = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))
        self.assertEqual(data['meta']['outOfScope'], list(model.OUTSIDE_MANUSCRIPT_SCOPE))
        self.assertLessEqual(set(model.OUTSIDE_MANUSCRIPT_SCOPE), set(model.SUBDOMAINS))   # a misspelt one would leave nothing out
        self.assertIn('!n.subdomains.some(s => state.fields.has(s))', html)   # drawn when a visitor chooses its subdomain or field

    def test_build_follows_the_journal_figure_rules(self):
        # Scientific Data: white only, one sans-serif face, sentence-case labels, the 183 mm export, a data dictionary
        html = self.build()[1]['index.html']
        self.assertIn('href="icon-dark.svg" media="(prefers-color-scheme: dark)"', html)
        self.assertNotIn('data-theme', html)
        self.assertNotIn('C[k]', html)                         # no colour by type: colour gives the infrastructure
        self.assertIn('"Helvetica Neue", Helvetica, Arial, sans-serif', html)
        for text in ('Generic infrastructure', 'Life sciences infrastructure', 'Data generation', 'Data integration',
                     'Regulatory assessment', 'Year first published',
                     'Before 2000', 'window.publicationSVG', '183mm', 'Data dictionary',
                     'Data and figures', 'with Creator chosen under Filters', '> Phase</label>',
                     'the earliest data life cycle phase they support', "row('Phase'", "row('Span'",
                     "{t: 'Span'", "{t: 'FSR type'", 'FIP declarations', '<span id="f-src-v">Sources</span>',
                     'Magagna et al. 2024, CEUR-WS Vol-3882',
                     *model.CREATOR_LANE_DEF):
            self.assertIn(text, html, text)

    def test_zenodo_is_told_the_authors_with_orcid_and_affiliation(self):
        meta = json.loads(self.build()[1]['.zenodo.json'])       # published with the dataset, for its Zenodo record
        self.assertEqual((meta['upload_type'], meta['license'], meta['title']),
                         ('dataset', 'cc-by-sa-4.0', model.new_document()['name']))
        self.assertEqual([(c['name'], 'https://orcid.org/' + c['orcid']) for c in meta['creators']],
                         [(f"{a['familyName']}, {a['givenName']}", a['@id']) for a in model.AUTHORS])
        self.assertEqual(meta['creators'][0]['affiliation'],
                         'National Institute for Public Health and the Environment (RIVM); Maastricht University')
        self.assertEqual(meta['contributors'], [{'name': model.CREATOR['name'], 'type': 'ResearchGroup'}])
        self.assertIn({'identifier': site.REPO, 'relation': 'isCompiledBy', 'resource_type': 'software'},
                      meta['related_identifiers'])               # the record links to the code
        self.assertIn({'identifier': model.PREPRINT['url'], 'relation': 'isSupplementTo',
                       'resource_type': 'publication-preprint'}, meta['related_identifiers'])   # and to the preprint

    def test_vocabulary_context_and_anchors_resolve_our_iris(self):
        import rdflib
        from rdflib import DCAT, DCTERMS, PROV, RDF, SKOS, Literal, URIRef
        self.enterContext(warnings.catch_warnings(action='ignore', category=DeprecationWarning))   # rdflib's own code
        S, t, ds = model.SCHEMA, rdflib.Namespace(model.TERMS), rdflib.Namespace(model.BASE + '#')
        fields = {'@context': model.CONTEXT, **dict.fromkeys(model.CURATED + model.RELATION_ORDER, 'x')}
        own = {p for p in rdflib.Graph().parse(data=json.dumps(fields), format='json-ld').predicates()
               if p.startswith(model.TERMS)}
        self.assertEqual(own, set())                           # every field is a schema.org, DCAT or FIP term, or none
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['ctd']['dateBasis'], by['oecd_gd']['maintained'] = 'release', 'unknown'
        by['ctd']['contactPoint'] = ['https://orcid.org/0000-0002-1825-0097']
        text = self.build(doc)[1]
        terms = rdflib.Graph().parse(data=text['terms.ttl'], format='turtle')
        self.assertEqual(set(terms), set(rdflib.Graph().parse(data=text['terms.jsonld'], format='json-ld')))
        self.assertEqual(json.loads(text['context.jsonld']), {'@context': model.CONTEXT})
        self.assertEqual(set(terms.subjects(RDF.type, RDF.Property)), set())
        data = rdflib.Graph().parse(data=text['fair-tox-ecosystem.jsonld'], format='json-ld')
        used = {x for triple in data for x in triple if x.startswith(model.TERMS)}
        self.assertLessEqual(used, set(terms.subjects(RDF.type, S.DefinedTerm)))   # every term of ours is defined
        root, exo, ctd = URIRef(model.BASE), URIRef('https://doi.org/10.25504/FAIRsharing.6hna78'), ds.ctd
        for triple in ((root, RDF.type, S.Dataset), (root, S.url, Literal(site.PAGES)),
                       (exo, S.about, URIRef(model.NCIT_TOXICOLOGY)),        # FAIRsharing's subject
                       (exo, S.about, URIRef('http://id.nlm.nih.gov/mesh/D000081413')),
                       (ctd, DCAT.theme, t['phase-regulatory-assessment']),
                       (exo, S.creativeWorkStatus, t['maintained-active']),
                       (exo, S.datePublished, Literal('2012-01')), (ctd, DCTERMS.issued, Literal('2004')),
                       (ds.oecd_gd, DCTERMS.date, Literal('2026')),
                       (exo, S.citation, URIRef('https://doi.org/10.1021/es2033857')),
                       (exo, S.sameAs, URIRef('https://fairsharing.org/FAIRsharing.6hna78')),
                       (exo, S.identifier, exo), (ctd, S.identifier, ctd), (exo, RDF.type, S.CreativeWork),
                       (exo, S.url, Literal('https://github.com/CTDbase/exposure-ontology')),
                       (exo, S.additionalType, Literal('Standard: terminology artefact')),
                       (ctd, DCAT.contactPoint, URIRef('https://orcid.org/0000-0002-1825-0097'))):
            self.assertIn(triple, data, triple)
        self.assertIsNone(data.value(ds.oecd_gd, S.creativeWorkStatus))   # unknown: nothing is stated
        for p in (S.about, DCAT.theme, S.creativeWorkStatus, DCAT.hadRole):   # controlled values are IRIs
            self.assertTrue(all(isinstance(o, URIRef) for o in data.objects(None, p)), p)
        record = data.value(root, S.subjectOf)                 # the catalog record of the CDIF Discovery profile
        self.assertEqual(set(data.objects(record, DCTERMS.conformsTo)), set(map(URIRef, site.CDIF)))
        self.assertEqual(data.value(data.value(record, S.maintainer), S.name), Literal(model.CREATOR['name']))
        attributions = set(data.objects(ctd, PROV.qualifiedAttribution))   # creator types, as qualified attributions
        self.assertEqual({data.value(a, RDF.type) for a in attributions}, {PROV.Attribution})
        self.assertIn(URIRef('http://www.ebi.ac.uk/efo/EFO_0009742'), {data.value(a, DCAT.hadRole) for a in attributions})
        self.assertEqual(data.value(record, S.about), root)
        self.assertEqual(str(data.value(data.value(root, S.identifier), S.value)), model.DOI)   # its Zenodo DOI
        self.assertEqual(len(set(data.objects(root, S.distribution))), len(site.DOWNLOADS))
        fields = set(data.objects(root, S.variableMeasured))          # each field with its term and description
        self.assertTrue(fields and all(data.value(v, S.propertyID) and data.value(v, S.description) for v in fields))
        sets = {name: t[name + '-values'] for name in model.TERM_SETS}
        self.assertEqual(set(terms.subjects(RDF.type, S.DefinedTermSet)), set(sets.values()))
        for name, s in sets.items():                           # a term of ours only where no outside concept exists
            mine = set(terms.subjects(S.inDefinedTermSet, s))
            self.assertEqual({str(terms.value(c, S.name)) for c in mine},
                             set(model.VOCABULARIES[name]) - set(model.SAME.get(name, {})), name)
            self.assertEqual(set(terms.objects(s, SKOS.hasTopConcept)), mine)   # the CDIF Concept Scheme profile
            self.assertTrue(terms.value(s, SKOS.definition), name)
            for c in mine:
                self.assertEqual(set(terms.objects(c, RDF.type)), {S.DefinedTerm, SKOS.Concept})
                self.assertTrue(terms.value(c, SKOS.definition), c)
                self.assertIn((c, SKOS.inScheme, s), terms)
        for triple in ((t['subdomains-conventional-toxicology'], SKOS.broadMatch, URIRef(model.NCIT_TOXICOLOGY)),
                       (t.implements, SKOS.closeMatch, URIRef(model.FIP + 'implements')),
                       (t.deprecates, SKOS.closeMatch, DCTERMS.replaces),
                       (t.uses, SKOS.broadMatch, DCTERMS.relation)):
            self.assertIn(triple, terms, triple)
        html = text['index.html']                              # each field shows its term; a fragment opens its resource
        meta = json.loads(re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S).group(1))['meta']
        self.assertEqual((meta['terms']['url'], meta['terms']['span'], meta['terms']['dateReleased']),
                         ('schema:url', 'dcat:theme', 'dct:issued'))
        anchors = {a for values in meta['termAnchors'].values() for a in values.values()}   # every term of ours
        self.assertEqual(anchors, {str(c)[len(model.TERMS):] for c in terms.subjects(RDF.type, S.DefinedTerm)})
        self.assertEqual((meta['termAnchors']['phase']['Data generation'], meta['termAnchors']['hadRole']['implements']),
                         ('phase-data-generation', 'implements'))
        for code in ("""<dt id="${esc(f.split(',')[0])}">""", """<dt id="${esc(dictId(v, k))}">""", "(META.termAnchors?.[v] || {})[k] ||",
                     'if (Object.hasOwn(byKey, hash)) select(hash);'):
            self.assertIn(code, html, code)


class LabelTest(unittest.TestCase):
    def test_figure_labels(self):
        self.assertEqual(site.label({'name': 'AOP-Wiki', 'alternateName': ['AOP-wiki']}), 'AOP-Wiki')
        self.assertEqual(site.label({'name': 'ChEBI (Chemical Entities of Biological Interest)',
                                     'alternateName': ['ChEBI']}), 'ChEBI')
        self.assertEqual(site.label({'name': 'Nanomaterial data integrated with AOP knowledge in RDF',
                                     'alternateName': ['vanrijn2024']}), 'Nanomaterial data integrated with AOP…')
        self.assertEqual(site.clean_alias({'name': 'AOP-helpFinder', 'alternateName': ['jaylet2023']}), '')

    def test_a_cut_label_does_not_end_on_a_stop_word(self):
        for name, cut in (('FAIR Cookbook recipe: Metadata for bioassay data with BAO', 'FAIR Cookbook recipe: Metadata…'),
                          ('Proposals to harmonise spreadsheets for toxicology data', 'Proposals to harmonise spreadsheets…'),
                          ('ISA extensions for toxicogenomics, metabolomics and more', 'ISA extensions for toxicogenomics…'),
                          ('Regulatory Forum Opinion Piece: The Interpretation', 'Regulatory Forum Opinion Piece…')):
            self.assertEqual(site.label({'name': name}), cut)
