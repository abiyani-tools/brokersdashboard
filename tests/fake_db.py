"""A reader and writer over dict-of-lists tables, mimicking the PostgREST helpers of src/live/db.py (no network)."""


class FakeDB:
    """Reader and writer over dict-of-lists tables."""

    def __init__(self):
        self.t = {}
        self.calls = []

    # reader
    def table(self, name, **eq):
        return [dict(r) for r in self.t.get(name, []) if all(str(r.get(k)) == str(v) for k, v in eq.items())]

    def columns(self, name, cols, order=None, limit=None, **eq):
        rows = self.table(name, **eq)
        if order:
            col, _, d = order.partition('.')
            rows.sort(key=lambda r: r[col], reverse=(d == 'desc'))
        rows = rows[:limit] if limit else rows
        return [{c: r[c] for c in cols.split(',')} for r in rows]

    def latest(self, name, column, **eq):
        v = [r[column] for r in self.table(name, **eq)]
        return max(v) if v else None

    # writer
    def insert(self, name, rows):
        self.calls.append(('insert', name))
        self.t.setdefault(name, []).extend(dict(r) for r in rows)
        return len(rows)

    def upsert(self, name, rows, on_conflict):
        self.calls.append(('upsert', name))
        tab = self.t.setdefault(name, [])
        for r in rows:
            key = tuple(r[k] for k in on_conflict)
            tab[:] = [x for x in tab if tuple(x[k] for k in on_conflict) != key]
            tab.append(dict(r))
        return len(rows)

    def update(self, name, values, **eq):
        for r in self.t.get(name, []):
            if all(str(r.get(k)) == str(v) for k, v in eq.items()):
                r.update(values)

    def delete(self, name, **filters):
        self.calls.append(('delete', name))
        ((col, spec),) = filters.items()
        op, _, val = spec.partition('.')
        assert op == 'lt'
        self.t[name] = [r for r in self.t.get(name, []) if not r[col] < val]

