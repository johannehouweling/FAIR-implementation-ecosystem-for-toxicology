import csv
import pathlib

from fairtox import edit, model
from test_fairtox import TempDir, fixture


class EditTest(TempDir):
    def test_a_drawn_relation_is_saved_and_logged_or_refused_and_can_be_taken_back(self):
        data, log = pathlib.Path(self.path('dataset.jsonld')), pathlib.Path(self.path('changes.csv'))
        model.save(fixture(), data)
        log.write_text('id,date,round,key,field,old,new,by,source\n', encoding='utf-8')
        files = lambda: (data.read_bytes(), log.read_bytes())
        before = files()
        doc = model.load(data)
        self.assertNotIn('implements', edit.labels(doc, 'exo', 'ctd', 'JH'))   # a standard does not implement a database
        self.assertIn('recommends', edit.labels(doc, 'oecd_gd', 'exo', 'JH'))
        with self.assertRaises(ValueError):
            edit.add('exo', 'implements', 'ctd', 'JH', data, log)
        self.assertEqual(files(), before)
        row, last = edit.add('oecd_gd', 'recommends', 'exo', 'JH', data, log)
        self.assertEqual(row, {'subject': 'oecd_gd', 'hadRole': 'recommends', 'target': 'exo', 'evidence': 'curator',
                               'source': '', 'reviewedBy': 'JH', 'note': ''})
        self.assertIn(row, model.relation_rows(model.load(data)))
        with open(log, newline='', encoding='utf-8') as f:
            [line] = csv.DictReader(f)
        self.assertEqual([line[k] for k in ('key', 'field', 'old', 'new', 'by', 'source')],
                         ['oecd_gd', 'relation', '(new)', 'recommends exo', 'JH', 'network editor'])
        edit.undo(last, data, log)
        self.assertEqual(files(), before)
