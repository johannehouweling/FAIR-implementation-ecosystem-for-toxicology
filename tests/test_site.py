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
                     'value="network"', '> Network</label>', 'value="subdomain-comparison"', '> Subdomain comparison</label>', '<input type="checkbox" id="t-links"> Show relations</label>', '<div id="net" ',
                     '> Lineage only</label>', '<details id="f-rel"', 'between(placed, true)', 'relOk(l.label)', '<details id="f-pair"', 'pairOk(l)', 'pair: new Set([0, 1, 2])', 'id="field-question"', 'markovClustering(', 'rel: new Set(RELS)', "laneChoice('status', 'discontinued', svg)", 'grow(drawnBy, !restoring)', 'function nameBox(', '<option value="" selected>Ungrouped</option>',
                     '<option value="circles">Circles by origin</option><option value="types">Circles by resource type</option></select>',
                     # the CiSE layout after the files it builds on
                     '<script src="cytoscape.min.js" defer></script>\n<script src="layout-base.js" defer></script>\n'
                     '<script src="avsdf-base.js" defer></script>\n<script src="cose-base.js" defer></script>\n'
                     '<script src="cytoscape-cise.js" defer></script>'):
            self.assertIn(code, html)
        self.assertEqual(re.findall(r'name="view" value="([a-z-]+)"', html),   # the tabs, in their order
                         ['timeline', 'fer-typology', 'subdomain-comparison', 'network', 'resources', 'about'])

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
                                              {'relation': '#tool', 'hadRole': 'related_to'}]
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
        self.assertEqual(a['lifeLinks']['extends'], [0, 0, 0, 0])  # the extension targets domain-agnostic infrastructure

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
        by['ctd']['qualifiedRelation'].append({'relation': by['tool']['@id'], 'reviewedBy': 'AB', 'hadRole': 'related_to'})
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
        by['ctd']['qualifiedRelation'].append({'relation': by['oecd_gd']['@id'], 'hadRole': 'related_to'})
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
            self.assertEqual(page.locator('#about table').count(), 5)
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
                                   'origin': 'Domain-agnostic', 'fairsharingType': 'Standard: model/format', 'manuscript': 'named'})
            ctd = next(r for r in doc['hasPart'] if r['key'] == 'ctd')
            ctd.update(phase='Data generation', span=['Data generation'], subdomains=['nanotoxicology'],
                       qualifiedRelation=[{'relation': '#s', 'hadRole': 'implements', 'evidence': 'curator',
                                           'reviewedBy': 'AB'}])
            self.build(doc)
            page.goto('about:blank')
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#subdomain-glossary')
            self.assertTrue(page.locator('#subdomain-glossary').is_visible())
            self.assertEqual(int(page.locator('#source-rows tr:last-child td').first.inner_text()), source_count + 1)
            self.assertEqual(page.locator('#screening tfoot td').all_inner_texts(), ['6', '4', '1', '1'])
            self.assertEqual(page.locator('#type-counts tfoot td').all_inner_texts(), ['1', '0', '2', '3'])
            self.assertEqual(page.locator('#domain-counts tfoot td').all_inner_texts(), ['1', '0', '1', '2'])
            self.assertEqual(page.locator('#link-counts thead tr:nth-child(2) th').all_inner_texts(),
                             ['Domain-agnostic', 'Life sciences', 'Either, n (%)'])
            self.assertEqual(page.locator('#link-counts tfoot td').all_inner_texts(), ['2', '1', '0', '1 (50.0%)'])
            self.assertEqual(page.locator('#life-links tfoot td').all_inner_texts(), ['0', '0', '0', '0'])
            self.assertFalse(page.locator('#venn .region').first.evaluate('t => t.classList.contains("empty")'))
            self.assertEqual(page.locator('#venn .region').first.evaluate('t => t.firstChild.data'), '1')
            self.assertIn(ctd['name'], page.locator('#venn .combo').first.get_attribute('aria-label'))
            page.locator('#venn .combo').first.hover()
            self.assertIn(ctd['name'], page.locator('#tip').inner_text())
            self.assertEqual(page.locator('#venn .phase.on').count(), 1)
            self.assertEqual(page.locator('#glossary [data-field="registry"]').count(), len(model.REGISTRIES))
            self.assertTrue(page.locator('#glossary dt a').evaluate_all(   # each term has its entry in the dictionary
                "as => as.every(a => document.getElementById('dict').contains(document.getElementById(a.hash.slice(1))))"))
            for field, vocab in (('phase', model.PHASES), ('subdomains', model.SUBDOMAINS), ('origin', model.ORIGIN)):
                self.assertEqual({model.concept(field, v) for v in vocab},
                                 set(page.locator(f'#glossary [data-field="{field}"] a').all_text_contents()))
            self.assertEqual(page.locator('#glossary [data-field="hadRole"]').count(), 0)   # linked where About names them
            self.assertEqual(set(page.locator('#infrastructure a:has(i)').all_text_contents()),
                             {k.replace('_', ' ') for k in model.RELATIONS})
            self.assertTrue(page.locator('a[href^="#g-"]').evaluate_all(   # no link to a term the glossary lacks
                "as => as.every(a => document.getElementById(a.hash.slice(1)))"))
            browser.close()

    def test_the_page_counts_principles_as_the_figure_script_does(self):
        # run in a browser: the FER typology view of the page counts what figures/fig2_fers.py counts, the resources
        # the figure draws (model.in_figure) under each principle of theirs, by origin, those only for regulatory
        # assessment apart
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['exo']['fsrType'], by['ctd']['fsrType'] = [model.FIP + 'Structured-vocabulary'], [model.FIP + 'Persistency-Policy']
        by['oecd_gd']['fsrType'] = [model.FIP + 'Metadata-schema']   # only for regulatory assessment
        self.build(doc)
        drawn = [r for r in model.normalise(doc)['hasPart'] if model.in_figure(r)]   # ctd; not exo, exposome only
        bar = lambda r: 'Regulatory' if model.lane(r) == 'Regulatory assessment' else r['origin'].capitalize()
        want = {p: {o: sum(p in r.get('principles', []) and bar(r) == o for r in drawn)
                    for o in (*map(str.capitalize, model.ORIGIN), 'Regulatory')} for p in model.PRINCIPLE_ORDER}
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True)   # the page links FAIRsharing's attribution image: no request
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#fer-typology')
            got = page.evaluate('Object.fromEntries(Object.keys(ENABLED_BY).map(p => '
                                '[p, Object.fromEntries(BARS.map(o => [o, enablers(p, o).length]))]))')
            browser.close()
        self.assertEqual(got, want)
        self.assertEqual((want['F4']['Toxicology'], want['F2']['Regulatory'], want['F2']['Toxicology']), (1, 1, 0))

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
        # whatever the width of the window; neither a resource nor the image can be dragged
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
        address = pathlib.Path(self.path('site'), 'index.html').as_uri() + '#network'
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
            places = 'JSON.stringify([cy.zoom(), cy.pan(), cy.nodes().map(n => [n.id(), n.position()])])'
            box = page.locator('#net').bounding_box()
            dot = page.evaluate('cy.nodes()[0].renderedPosition()')
            before, pulled = page.evaluate(places), []
            for x, y in ((box['x'] + dot['x'], box['y'] + dot['y']), (box['x'] + 30, box['y'] + 30)):   # a dot, and the empty corner
                page.mouse.move(x, y)
                page.mouse.down()
                page.mouse.move(x + 60, y + 40, steps=6)
                pulled.append(page.evaluate(places))
                page.mouse.up()
            page.wait_for_timeout(300)
            after, selected = page.evaluate(places), page.evaluate('state.sel')
            browser.close()
        self.assertEqual((got[0]['version'], got[0]['lines']), ('3.35.0', want))
        self.assertEqual(got[0]['at'], got[1]['at'])
        self.assertLess(*row)   # grouped by infrastructure, the toxicology resource lies left of the regulatory one
        self.assertEqual((pulled, after, selected), ([before, before], before, None))   # nothing moved, and a pull is no click

    def test_the_subdomain_comparison_draws_what_toxicology_takes_from_the_life_sciences_and_from_itself(self):
        # run in a browser: of the relations implements, extends, profiles and related_to, the Subdomain comparison draws
        # those between a life science resource and a toxicology resource, and in its second drawing those between two
        # toxicology resources, each time with their resources and no other. A group of life science resources is named
        # by its FER types, with the FAIR principles those types enable. The Origin filter shows as off the origins
        # a drawing has no place for. Choosing a subdomain that the figure leaves out builds the network anew, and the
        # drawing with it. A click on a resource opens its details and moves nothing, and neither a resource nor the
        # image can be dragged. The Network view opens ungrouped, with every resource at its place and the filter back
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        other = {k: v for k, v in by['exo'].items() if k not in ('fairsharingRecord', 'fairsharingMatch')}
        doc['hasPart'].append(other | {'key': 'exd', 'name': 'Exposome database', 'alternateName': ['EXD']})   # of the exposome alone
        by['exo']['origin'] = 'Life Sciences'
        by['exo']['fsrType'] = [model.FIP + 'Structured-vocabulary', model.FIP + 'Semantic-model']
        for field in ('phase', 'span', 'creatorType', 'subdomains'):
            del by['exo'][field]
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#ctd', 'hadRole': 'related_to', 'evidence': 'curator'}]
        self.build(doc)
        seen = """() => ({dots: cy.nodes().not('.gone').map(n => n.id()).sort(),
          lines: [...document.querySelectorAll('#still .rel')].map(p => p.dataset.k).sort(),
          off: [...document.querySelectorAll('#f-lanes > .chip input:disabled')].map(i => i.parentNode.textContent.trim())})"""
        view = 'JSON.stringify([cy.zoom(), cy.pan(), cy.nodes().not(".gone").map(n => [n.id(), n.position()])])'
        errors = []
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True, viewport={'width': 1440, 'height': 900}, reduced_motion='reduce')
            page.on('pageerror', lambda error: errors.append(str(error)))
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri() + '#subdomain-comparison')
            page.wait_for_function('cy && comparison.stage')
            got = [page.evaluate(seen)]
            groups = page.evaluate("[...document.querySelectorAll('#still .hub .name')].map(t => [...t.children].map(s => s.textContent).join(' '))")
            page.click('#more-b')
            page.click('#f-sub > summary')
            page.click('#f-sub [data-value="exposome"] input')   # its resource joins the network, which is built anew
            page.wait_for_function("cy.getElementById('exd').nonempty() && comparison.stage")
            got.append(page.evaluate(seen))
            page.keyboard.press('Escape')   # the filters as they were: the network is built once more
            page.wait_for_function("cy.getElementById('exd').empty() && comparison.stage")
            got.append(page.evaluate(seen))
            page.click('#more-b')
            before, pulled = page.evaluate(view), []
            box = page.locator('#net').bounding_box()
            dot = page.evaluate("cy.getElementById('ctd').renderedPosition()")
            x, y = box['x'] + dot['x'], box['y'] + dot['y']
            for a, b in ((x, y), (box['x'] + box['width'] - 30, box['y'] + 60)):   # a dot, and an empty corner
                page.mouse.move(a, b)
                page.mouse.down()
                page.mouse.move(a - 60, b + 40, steps=6)
                pulled.append(page.evaluate(view))
                page.mouse.up()
            page.mouse.click(x, y)
            page.wait_for_function('state.sel')
            chosen = [page.evaluate('state.sel'), page.evaluate(view)]
            page.keyboard.press('Escape')
            page.click('#ways [data-v="within"]')
            page.wait_for_function('comparison.stage.inner')
            got.append(page.evaluate(seen))
            page.click('#view label:has-text("Network")')
            page.wait_for_function('!document.querySelector("#t-group").hidden')
            network = page.evaluate("""[document.querySelector('#t-group').value, document.querySelectorAll('#f-lanes > .chip input:disabled').length,
              cy.nodes().filter(n => { const h = n.scratch('_home'), p = n.position(); return Math.hypot(h.x - p.x, h.y - p.y) > 1; }).length]""")
            for name, inner in (('within-toxicology', True), ('from-the-life-sciences', False)):   # the address of each drawing,
                page.goto(page.url.split('#')[0] + '#' + name)                                    # in the open page and in a new one
                for again in (page.reload, lambda: None):
                    page.wait_for_function('inner => comparison.on() && !!comparison.stage?.inner === inner', arg=inner, timeout=5000)
                    again()
            browser.close()
        first = {'dots': ['ctd', 'exo'], 'lines': ['exo ctd implements'], 'off': ['Domain-agnostic']}
        self.assertEqual(got, [first, first, first, {'dots': ['ctd', 'oecd_gd'], 'lines': ['ctd oecd_gd related_to'],
                                                    'off': ['Domain-agnostic', 'Life sciences']}])
        self.assertEqual(groups, ['Structured vocabulary and semantic model (I2,\xa0I3)', 'No subdomain'])
        self.assertEqual(errors, [])
        self.assertEqual((pulled, chosen), ([before, before], ['ctd', before]))
        self.assertEqual(network, ['', 0, 0])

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
        for i in range(24):   # 24 more, domain-agnostic and life science standards and databases, each related to some others
            doc['hasPart'].append({'key': f'r{i:02}', 'name': f'Resource {i}', 'decision': 'include', 'date': str(2001 + i % 20),
                                   'origin': ('Life Sciences', 'Domain-agnostic')[i % 2],
                                   'fairsharingType': ('Standard: model/format', 'Database: repository')[i % 3 // 2],
                                   'qualifiedRelation': [{'relation': f'#r{b:02}', 'hadRole': 'related_to', 'evidence': 'curator'}
                                                         for a, b in sorted(pairs) if a == i] +
                                   ([{'relation': '#ctd', 'hadRole': 'related_to', 'evidence': 'curator'}] if i < 10 else [])})
        self.build(doc)
        address = pathlib.Path(self.path('site'), 'index.html').as_uri() + '#network'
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
                    page.evaluate('() => { state.pair = new Set([0, 1]); render(); }')   # no relation between two domain-agnostic
                    page.select_option('#t-group', g)                                     # or life science resources
                    seen[g] = page.evaluate(homes)
                    # the relations between two domain-agnostic or life science resources too, which the view leaves out on opening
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
        self.assertTrue(note.startswith('Each circle represents a resource origin (domain-agnostic, life sciences, toxicology or regulatory), shape indicates resource type'))

    def test_the_print_timeline_draws_the_directed_relations_between_toxicology_resources_bold(self):
        # run in a browser: in print a directed relation between two toxicology resources is strong and over the others,
        # a related_to one and one that reaches domain-agnostic infrastructure are light; on screen all are alike. The toxicology
        # lanes carry their names in print as on screen, in italics and not bold, also by creator, with a line between the phases, and so does,
        # in bold, a domain-agnostic lane too low for its name along the bar.
        # A line runs from the end of the earlier name to the later marker, round a marker in its way, also on one track;
        # without room it starts at the marker, and two resources of one year are joined by a bracket. The step of the figure script, which the script holds as this
        # test does, takes the relation among domain-agnostic resources out of the figure
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('needs the figures group and Google Chrome: uv sync --all-groups')
        doc = fixture()
        by = {r['key']: r for r in doc['hasPart']}
        by['tool'].update(decision='include', date='2000')
        by['ctd']['qualifiedRelation'] = [{'relation': '#tool', 'hadRole': 'implements', 'evidence': 'curator'}]
        by['oecd_gd']['qualifiedRelation'] = [{'relation': '#ctd', 'hadRole': 'recommends', 'evidence': 'curator'}]
        doc['hasPart'] += [{**by['ctd'], 'key': 'ctd2', 'name': 'Another database', 'phase': 'Data generation',
                            'span': ['Data generation'], 'qualifiedRelation': [
                               {'relation': '#ctd', 'hadRole': 'related_to', 'evidence': 'curator'}]},
                           {'key': 'web', 'name': 'A web standard', 'decision': 'include', 'date': '1999', 'origin': 'Domain-agnostic',
                            'fairsharingType': 'Standard: model/format',   # a relation among domain-agnostic resources
                            'qualifiedRelation': [{'relation': '#tool', 'hadRole': 'related_to', 'evidence': 'curator'}]},
                           {'key': 'old', 'name': 'An old test guideline', 'decision': 'include', 'date': '1981',
                            'origin': 'Domain-agnostic', 'fairsharingType': 'Policy: institution'}]   # longer than its column
        self.build(doc)
        chip = 'Domain-agnostic and life science resources'   # the figure script finds the group by this name
        script = pathlib.Path(__file__).resolve().parents[1].joinpath('figures', 'fig1_ecosystem.py').read_text(encoding='utf-8')
        self.assertIn(f"page.get_by_label('{chip}', exact=True)", script)
        self.assertIn("page.get_by_label('Show relations', exact=True)", script)   # and switches the relations on
        printed = "new DOMParser().parseFromString(publicationSVG(), 'image/svg+xml')"
        # the widths of the lines of the print figure, group by group from below
        lines = (f"[...{printed}.querySelectorAll('svg > g[fill=\"none\"]')].map(g => [...g.querySelectorAll('path')]"
                 ".map(p => p.getAttribute('stroke-width')))")
        titles = (f"[...{printed}.querySelectorAll('text')].map(t => t.textContent)"
                  ".filter(t => [...META.lanes, ...META.creatorLanes].includes(t))")
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel='chrome')
            page = browser.new_page(offline=True, viewport={'width': 1440, 'height': 900})
            page.goto(pathlib.Path(self.path('site'), 'index.html').as_uri())
            page.get_by_label('Show relations', exact=True).evaluate('box => box.checked || box.click()')   # as the figure script does
            page.wait_for_function('document.querySelector("#fig g.edge")')
            screen = page.evaluate("[...document.querySelectorAll('#fig g.edge path')].map(p => p.getAttribute('stroke-width'))")
            every, phases = page.evaluate(lines), page.evaluate(titles)
            dividers = page.evaluate(f"{printed}.querySelectorAll(`path[stroke='${{C.grid}}']`).length")
            names = page.evaluate(f"[...{printed}.querySelectorAll('text')].map(t => [t.textContent, t.getAttribute('text-anchor')])")
            italics = page.evaluate(f"[...{printed}.querySelectorAll('[font-style=italic]:not([font-weight])')].map(t => t.textContent)")
            shown = page.evaluate(titles.replace(printed, "document.getElementById('fig')"))
            page.evaluate("document.getElementById('by-creator').click()")
            creators = page.evaluate(titles)
            page.evaluate("document.getElementById('by-creator').click()")
            page.get_by_label(chip, exact=True).evaluate('box => box.checked && box.click()')   # as the figure script does
            groups, figure = page.evaluate('[...state.pair].sort()'), page.evaluate(lines)
            earlier = {'x': 100, 'y': 50, 'l': 98, 'r': 140}
            free, turned, near, column, over = page.evaluate('([s, ...ts]) => ts.map(([t, ...others]) => printLine(s, t, others, PRINT))', [
                earlier, [{'x': 240, 'y': 90, 'l': 238}], [{'x': 240, 'y': 90, 'l': 238}, {'x': 189, 'y': 70}],
                [{'x': 120, 'y': 90, 'l': 118}], [{'x': 100, 'y': 90, 'l': 98}], [{'x': 502, 'y': 50, 'l': 500}, {'x': 216, 'y': 50}]])
            browser.close()
        self.assertEqual((free, near, column, over), ('M141 50C189 50 189 90 237 90', 'M100 53Q100 90 117 90', 'M97 50C91 50 91 90 97 90',
                                                      'M100 47C100 46.7 502 46.7 502 47'))
        self.assertRegex(turned, r'^M141 50C179\.\d+ 50 179\.\d+ 90 237 90$')
        self.assertEqual((len(screen), len(set(screen))), (4, 1))
        self.assertIn(['An old test guideline', 'start'], names)   # in full, on past the axis break
        self.assertEqual(every, [['0.25'] * 3, ['0.4']])
        self.assertEqual((groups, figure), ([0, 1], [['0.25'] * 2, ['0.4']]))   # without the one among domain-agnostic resources
        self.assertEqual((phases, creators), (['Domain-agnostic infrastructure', 'Data integration', 'Data generation', 'Regulatory assessment'],
                                              ['Domain-agnostic infrastructure', 'Made by regulators', 'Made jointly']))
        self.assertEqual((dividers, italics, shown), (3, phases[1:], phases))

    def test_fields_light_what_they_use_and_escape_returns_to_the_whole_timeline(self):
        # run in a browser: the address #nanotoxicology chooses that field above the timeline; its resource is lit and
        # named. A click on a second field adds it, also to the address, which opens both again; a click on the first
        # leaves it; Escape returns to the whole timeline. The fields hold in the Network view, which
        # lights their resources, and in the FER typology, which counts theirs alone; a type chosen in the key narrows
        # the timeline within them. The buttons and the Subdomains list are one choice; the subdomains the
        # figure leaves out have no button, but the list and the address choose them. A field leaves out the relations
        # between two domain-agnostic or life science resources until no field is chosen. A selected resource lights itself and
        # its neighbours, its relations drawn in full, the others leave no trace, and the overview keeps every name; with
        # Show relations off, as the timeline opens, its relations are the only ones drawn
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
          hash: location.hash})"""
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
            page.click('#view label:has-text("Network")')
            page.wait_for_function('cy && cy.nodes(".lit").length')
            across = [page.evaluate("cy.nodes('.lit').map(n => n.id()).sort()")]
            page.click('#view label:has-text("FER typology")')
            across += [page.evaluate('NODES.filter(counted).map(n => n.key).sort()'), page.locator('#field-question').is_visible()]
            page.click('#view label:has-text("Timeline")')
            database = '#fig .lane-choice[data-kind="type"][data-name="database"]'
            page.click(database)
            across.append(page.evaluate(keys % ':not(.dim)'))
            page.click(database)
            page.click('#field-buttons [data-field="nanotoxicology"]')
            got.append(page.evaluate(seen))
            page.click('#field-buttons [data-field="toxicogenomics"]')   # no field left: all three again
            pairs.append(page.evaluate('[...state.pair].sort()'))
            page.click('#field-buttons [data-field="toxicogenomics"]')
            page.keyboard.press('Escape')
            pairs.append(page.evaluate('[...state.pair].sort()'))
            after = page.evaluate(keys % '')
            lines = "[...document.querySelectorAll('#fig g.edge')].filter(g => g.style.opacity !== '0').length"
            alone = [page.evaluate(lines), page.text_content('#count')]   # the timeline opens without its relations
            page.evaluate("select('ctd')")
            alone += [page.evaluate(lines), page.evaluate("document.querySelectorAll('#fig g.edge.full').length"), page.text_content('#count')]
            page.evaluate('closePanel()')
            alone.append(page.evaluate(lines))
            page.check('#t-links')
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
        both = {'chosen': ['Nanotoxicology', 'Toxicogenomics'], 'hash': '#nanotoxicology+toxicogenomics'}
        self.assertEqual(got, [{'chosen': ['Nanotoxicology'], 'hash': '#nanotoxicology'}, both | {'lit': ['ctd', 'exo']}, both,
                               {'chosen': ['Toxicogenomics'], 'hash': '#toxicogenomics'}])
        self.assertEqual(after, ['ctd', 'exo', 'oecd_gd'])
        self.assertEqual(len(buttons), len(model.SUBDOMAINS) - len(model.OUTSIDE_MANUSCRIPT_SCOPE))
        self.assertFalse(set(buttons) & set(model.OUTSIDE_MANUSCRIPT_SCOPE))
        self.assertEqual(shared, [['nanotoxicology', 'toxicogenomics'], ['Toxicogenomics'], ['exposome']])
        self.assertEqual(pairs, [[0, 1], [0, 1, 2], [0, 1, 2]])
        self.assertEqual(selected, [['oecd_gd'], ['ctd', 'exo', 'oecd_gd'], 1, 0])
        self.assertEqual(alone, [0, '3 resources, 0 relations', 1, 1, '3 resources (2 active), 1 relation', 0])
        self.assertEqual(across, [['ctd', 'exo'], ['ctd', 'exo'], True, ['ctd']])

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
            'tool': ('Domain-agnostic infrastructure', 'Domain-agnostic infrastructure', False)})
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
        for text in ('Domain-agnostic infrastructure', 'Life sciences infrastructure', 'Data generation', 'Data integration',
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
                       (t.deprecates, SKOS.closeMatch, DCTERMS.replaces)):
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
        self.assertEqual(site.label({'name': 'Digital Object Identifier', 'shortName': 'DOI'}), 'DOI')
        self.assertEqual([site.abbr({'name': n, 'shortName': s}) for n, s in (
            ('Digital Object Identifier', 'DOI'), ('ChEBI (Chemical Entities of Biological Interest)', 'ChEBI'))], ['DOI', ''])
        self.assertEqual(site.label({'name': 'Nanomaterial data integrated with AOP knowledge in RDF',
                                     'alternateName': ['vanrijn2024']}), 'Nanomaterial data integrated with AOP…')

    def test_a_cut_label_does_not_end_on_a_stop_word(self):
        for name, cut in (('FAIR Cookbook recipe: Metadata for bioassay data with BAO', 'FAIR Cookbook recipe: Metadata…'),
                          ('Proposals to harmonise spreadsheets for toxicology data', 'Proposals to harmonise spreadsheets…'),
                          ('ISA extensions for toxicogenomics, metabolomics and more', 'ISA extensions for toxicogenomics…'),
                          ('Regulatory Forum Opinion Piece: The Interpretation', 'Regulatory Forum Opinion Piece…')):
            self.assertEqual(site.label({'name': name}), cut)
