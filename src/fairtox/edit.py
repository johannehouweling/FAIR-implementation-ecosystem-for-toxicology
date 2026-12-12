"""`fairtox edit`: the dashboard on this computer only, where a line drawn from one dot of the Network view to another
is saved as a relation in the dataset. A relation takes only a label that leaves model.check with no new error or
warning; it is signed with the curator's initials, with evidence curator, and logged in the change log as a read-back
of the sheet logs one. Its line goes into the sheet the same day, as for any change made outside it."""
import copy
import datetime as dt
import http.server
import json
import os
import threading
from importlib.resources import files
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from fairtox import model

# lodash and the extension of Cytoscape.js that draws a line from one dot to another, at fixed versions and checked by
# their hashes; only this page loads them
SCRIPTS = [('https://cdn.jsdelivr.net/npm/lodash@4.17.21/lodash.min.js',
            'sha384-H6KKS1H1WwuERMSm+54dYLzjg0fKqRK5ZRyASdbrI/lwrCc6bXEmtGYr5SwvP1pZ'),
           ('https://cdn.jsdelivr.net/npm/cytoscape-edgehandles@4.0.1/cytoscape-edgehandles.js',
            'sha384-ngG8OYN6HHni2WlvaOkG+9oyrGHFKl2YdsFeq+2tCR9kPeq+tk9poeIHr/Gi5LW9')]


def _there(doc, subject, target):
    return {x['hadRole'] for x in model.relation_rows(doc) if (x['subject'], x['target']) == (subject, target)}


def _with(doc, subject, role, target, by):
    """A copy of the dataset with the relation added. The editor only adds: it never changes a relation there is."""
    if role in _there(doc, subject, target):
        raise ValueError(f'{subject} {role} {target} is in the dataset already')
    new = copy.deepcopy(doc)
    model.set_relation(new, subject, role, target, evidence='curator', reviewedBy=by)
    return new


def _worse(doc, new):
    """The errors of `new`, and the warnings it has that `doc` has not."""
    errors, warnings = model.check(new)
    return errors + sorted(set(warnings) - set(model.check(doc)[1]))


def labels(doc, subject, target, by):
    """The labels a relation from subject to target can take: those that add no error or warning."""
    there = _there(doc, subject, target)
    return [role for role in model.RELATIONS
            if role not in there and not _worse(doc, _with(doc, subject, role, target, by))]


def add(subject, role, target, by, dataset=model.DATASET, changes=model.CHANGES):
    """Save the relation and log it; returns the relation as written and what undo() needs to take it back. Saves
    nothing and raises ValueError when the relation would add an error or a warning."""
    doc = model.load(dataset)
    new = _with(doc, subject, role, target, by)
    worse = _worse(doc, new)
    if worse:
        raise ValueError('; '.join(worse))
    before, size = Path(dataset).read_bytes(), os.path.getsize(changes)
    model.save(new, dataset)
    saved = model.load(dataset)
    model.log_changes(model.diff(doc, saved), f'network editor {dt.date.today()}', 'network editor', {subject: by},
                      changes)
    row = next(x for x in model.relation_rows(saved)
               if (x['subject'], x['hadRole'], x['target']) == (subject, role, target))
    return row, (before, size, Path(dataset).read_bytes(), os.path.getsize(changes))


def undo(last, dataset=model.DATASET, changes=model.CHANGES):
    """Put the dataset and the change log back as they were before a save, if neither has changed since."""
    before, size, after, size_after = last
    if Path(dataset).read_bytes() != after or os.path.getsize(changes) != size_after:
        raise ValueError('the dataset or the change log changed since; nothing was taken back')
    Path(dataset).write_bytes(before)
    with open(changes, 'r+b') as f:
        f.truncate(size)


def page(build, outdir):
    """The dashboard as `build(outdir)` writes it, with the scripts of the editor added."""
    build(outdir)
    index = Path(outdir, 'index.html')
    tags = ''.join(f'<script src="{src}" integrity="{sri}" crossorigin="anonymous" defer></script>'
                   for src, sri in SCRIPTS)
    index.write_text(index.read_text(encoding='utf-8').replace(
        '</body>', f'{tags}<script src="editor.js" defer></script></body>'), encoding='utf-8')
    Path(outdir, 'editor.js').write_bytes(files('fairtox').joinpath('editor.js').read_bytes())


def serve(build, by, port, outdir='build/edit'):
    """Serve the editor at 127.0.0.1 only; the page is built again from the dataset whenever it is opened. A change is
    taken only from this page itself (its Origin, by either name of this computer), never from another site, and one
    at a time."""
    origins, saves, lock = {f'http://127.0.0.1:{port}', f'http://localhost:{port}'}, [], threading.Lock()

    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=outdir, **k)

        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == '/labels':
                q = {k: v[0] for k, v in parse_qs(url.query).items()}
                try:
                    return self.answer(200, labels(model.load(), q['subject'], q['target'], by))
                except KeyError:
                    return self.answer(404, [])
            if url.path in ('/', '/index.html'):
                with lock:
                    page(build, outdir)
            return super().do_GET()

        def do_POST(self):
            if self.headers.get('Origin') not in origins:
                return self.answer(403, {'problem': 'changes are taken from the editor page only'})
            if self.path not in ('/relation', '/undo'):
                return self.answer(404, {})
            with lock:
                return self.change()

        def change(self):
            try:
                if self.path == '/undo':
                    if not saves:
                        return self.answer(409, {'problem': 'nothing to take back'})
                    undo(saves[-1])
                    saves.pop()
                    return self.answer(200, {})
                q = json.loads(self.rfile.read(int(self.headers.get('Content-Length') or 0)))
                row, last = add(q['subject'], q['hadRole'], q['target'], by)
                saves.append(last)
                return self.answer(200, row)
            except (ValueError, KeyError) as e:
                return self.answer(409, {'problem': str(e)})

        def answer(self, status, value):
            body = json.dumps(value).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    page(build, outdir)
    with http.server.ThreadingHTTPServer(('127.0.0.1', port), Handler) as server:
        print(f'http://127.0.0.1:{port}/#relations (Ctrl+C stops)', flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
