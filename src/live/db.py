"""E6 — readers. Both expose `table(name, **eq_filters) -> list[dict]`.

SnapshotReader reads snapshot/db_snapshot_*.json ({"tables": {name: [rows]}} or {name: [rows]}).
SupabaseReader reads PostgREST with the service key from the environment. The key is never
accepted as an argument, never stored on the instance in printable form, and never logged.
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Callable

DEFAULT_URL = "https://everjfpbnlbcpuarnhob.supabase.co"
KEY_ENV = "SUPABASE_SERVICE_KEY"
URL_ENV = "SUPABASE_URL"
PAGE = 1000
# Each sb_* table's primary key, the order SupabaseReader pages it in. PostgREST pages with Range headers, and without
# an order Postgres returns rows in no fixed order, so successive pages of a table over PAGE rows can overlap (a row
# twice) and leave others out. That happened on 23 Nov 2026: MOSL's 2,483 sb_share_prices rows came back with
# repeats, and its P/B upsert failed with "ON CONFLICT DO UPDATE command cannot affect row a second time".
PK_ORDER = {
    "sb_assumptions": "broker_id,key",
    "sb_broker_daily": "broker_id,snapshot_date,metric,period_key",
    "sb_brokers": "broker_id",
    "sb_calendar": "trade_date",
    "sb_cdsl_series": "series_key,period_date",
    "sb_calibration": "run_id,segment,period_key,param",
    "sb_daily_revenue": "run_id,trade_date,segment",
    "sb_disclosure_facts": "fact_id",
    "sb_documents": "doc_id",
    "sb_input_saves": "id",
    "sb_market_daily": "trade_date,dataset,metric,source",
    "sb_market_monthly": "fy_month,dataset,metric,source",
    "sb_parity_expected": "broker_id,kind,key",
    "sb_parity_pins": "broker_id,key,period_key",
    "sb_pat_lines": "run_id,period_key,line,scenario",
    "sb_runs": "run_id",
    "sb_share_prices": "broker_id,trade_date",
    "sb_summary_cells": "run_id,panel,period_type,period_key,table_name,row_label",
    "sb_valuation_lines": "run_id,section,period_key,line,scenario",
}


class MissingCredentials(RuntimeError):
    pass


class SnapshotReader:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        data = json.loads(self.path.read_text())
        self._tables = data.get("tables", data)

    def table(self, name: str, **eq) -> list[dict]:
        if name not in self._tables:
            raise KeyError(f"{name} not in snapshot {self.path.name}")
        rows = self._tables[name]
        return [r for r in rows if all(str(r.get(k)) == str(v) for k, v in eq.items())]


class SupabaseReader:
    def __init__(self, url: str | None = None, session=None, page_size: int = PAGE):
        key = os.environ.get(KEY_ENV)
        if not key:
            raise MissingCredentials(f"{KEY_ENV} is not set; the live DB reader needs the service key")
        self.url = (url or os.environ.get(URL_ENV) or DEFAULT_URL).rstrip("/")
        self.page_size = page_size
        if session is None:
            import requests
            session = requests.Session()
        self._session = session
        self._headers: Callable[[], dict] = lambda: {
            "apikey": key, "Authorization": f"Bearer {key}", "Accept": "application/json"}

    def __repr__(self) -> str:
        return f"SupabaseReader(url={self.url!r})"

    def table(self, name: str, **eq) -> list[dict]:
        params = {"select": "*"}
        if name in PK_ORDER:   # a fixed order, so the pages are disjoint slices of one sequence (see PK_ORDER)
            params["order"] = PK_ORDER[name]
        params.update({k: f"eq.{v}" for k, v in eq.items()})
        rows: list[dict] = []
        start = 0
        while True:
            headers = self._headers()
            headers["Range-Unit"] = "items"
            headers["Range"] = f"{start}-{start + self.page_size - 1}"
            resp = self._session.get(f"{self.url}/rest/v1/{name}", params=params, headers=headers, timeout=60)
            if resp.status_code not in (200, 206):
                # Body only; headers carry the key and are never echoed.
                raise RuntimeError(f"GET {name} failed: HTTP {resp.status_code} {resp.text[:200]}")
            page = resp.json()
            rows.extend(page)
            if len(page) < self.page_size:
                return rows
            start += self.page_size

    def columns(self, name: str, cols: str, order: str | None = None, limit: int | None = None, **eq) -> list[dict]:
        """Only `cols` (comma list) of the rows matching **eq, optionally `order` ("as_of.desc") and the first `limit`."""
        params = {"select": cols}
        if order:
            params["order"] = order
        if limit:
            params["limit"] = str(limit)
        params.update({k: f"eq.{v}" for k, v in eq.items()})
        resp = self._session.get(f"{self.url}/rest/v1/{name}", params=params, headers=self._headers(), timeout=60)
        if resp.status_code not in (200, 206):
            raise RuntimeError(f"GET {name} failed: HTTP {resp.status_code} {resp.text[:200]}")
        return resp.json()

    def latest(self, name: str, column: str, **eq):
        """The largest value of `column` among the rows matching **eq (None if there are none): one row, not the table."""
        params = {"select": column, "order": f"{column}.desc", "limit": "1"}
        params.update({k: f"eq.{v}" for k, v in eq.items()})
        headers = self._headers()
        headers["Range-Unit"], headers["Range"] = "items", "0-0"
        resp = self._session.get(f"{self.url}/rest/v1/{name}", params=params, headers=headers, timeout=60)
        if resp.status_code not in (200, 206):
            raise RuntimeError(f"GET {name} failed: HTTP {resp.status_code} {resp.text[:200]}")
        page = resp.json()
        return page[0][column] if page else None


class CachingReader:
    """Reads each (table, filter) once: the Angel run and the Groww run share the calendar and exchange data."""

    def __init__(self, reader):
        self._reader, self._cache = reader, {}

    def __repr__(self) -> str:
        return repr(self._reader)

    def table(self, name: str, **eq) -> list[dict]:
        key = (name, tuple(sorted((k, str(v)) for k, v in eq.items())))
        if key not in self._cache:
            self._cache[key] = self._reader.table(name, **eq)
        return self._cache[key]


def reader_from_env(snapshot: str | Path | None = None):
    """Snapshot if a path is given (tests, local runs), else the DB (CI / daily job)."""
    return SnapshotReader(snapshot) if snapshot else SupabaseReader()


class SupabaseWriter:
    """PostgREST inserts / updates with the service key from the environment (same rules as the reader)."""

    def __init__(self, url: str | None = None, session=None, chunk: int = 500):
        key = os.environ.get(KEY_ENV)
        if not key:
            raise MissingCredentials(f"{KEY_ENV} is not set; publishing needs the service key")
        self.url = (url or os.environ.get(URL_ENV) or DEFAULT_URL).rstrip("/")
        self.chunk = chunk
        if session is None:
            import requests
            session = requests.Session()
        self._session = session
        self._headers: Callable[[], dict] = lambda: {
            "apikey": key, "Authorization": f"Bearer {key}", "Content-Type": "application/json",
            "Prefer": "return=minimal"}

    def __repr__(self) -> str:
        return f"SupabaseWriter(url={self.url!r})"

    def _check(self, resp, what):
        if resp.status_code not in (200, 201, 204):
            raise RuntimeError(f"{what} failed: HTTP {resp.status_code} {resp.text[:300]}")

    def insert(self, table: str, rows: list[dict], returning: bool = False):
        """Rows inserted (count), or with returning=True the inserted rows as the DB stored them (ids filled)."""
        out: list[dict] = []
        for i in range(0, len(rows), self.chunk):
            part = rows[i:i + self.chunk]
            headers = self._headers()
            if returning:
                headers["Prefer"] = "return=representation"
            resp = self._session.post(f"{self.url}/rest/v1/{table}", data=json.dumps(part), headers=headers,
                                      timeout=120)
            self._check(resp, f"insert into {table} (rows {i}..{i + len(part) - 1})")
            if returning:
                out.extend(resp.json())
        return out if returning else len(rows)

    def upsert(self, table: str, rows: list[dict], on_conflict: tuple[str, ...]) -> int:
        """Insert rows, replacing any row with the same `on_conflict` key (the table's primary key)."""
        headers = self._headers()
        headers["Prefer"] = "resolution=merge-duplicates,return=minimal"
        params = {"on_conflict": ",".join(on_conflict)}
        for i in range(0, len(rows), self.chunk):
            part = rows[i:i + self.chunk]
            resp = self._session.post(f"{self.url}/rest/v1/{table}", params=params, data=json.dumps(part),
                                      headers=headers, timeout=120)
            self._check(resp, f"upsert into {table} (rows {i}..{i + len(part) - 1})")
        return len(rows)

    def delete(self, table: str, **filters) -> None:
        """DELETE rows matching PostgREST filters, e.g. delete('sb_cdsl_valuation', as_of='lt.2026-11-04'). A filter is
        required (an unfiltered DELETE would empty the table)."""
        if not filters:
            raise ValueError("delete needs at least one filter")
        resp = self._session.delete(f"{self.url}/rest/v1/{table}", params=filters, headers=self._headers(), timeout=60)
        self._check(resp, f"delete from {table}")

    def update(self, table: str, values: dict, **eq) -> None:
        params = {k: f"eq.{v}" for k, v in eq.items()}
        resp = self._session.patch(f"{self.url}/rest/v1/{table}", params=params, data=json.dumps(values),
                                   headers=self._headers(), timeout=60)
        self._check(resp, f"update {table}")
