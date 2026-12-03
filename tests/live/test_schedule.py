"""The daily runs come after ExchangesDash's MCX contract count, and the freshness check after the daily runs.

MCX's bhavcopy only reaches the owner's mcx_commodity_daily from 05:30 IST (00:00 UTC); their 00:30 UTC slot (or the
MCX-only 01:45 UTC slot) then publishes day D's count. Runs before 00:30 UTC always stayed a day behind (3 Dec 2026).
"""
import re
from pathlib import Path

WF = Path(__file__).parents[2] / '.github' / 'workflows'


def crons(name):
    """[(minute_of_day_utc, day_of_week_field)] of a workflow's schedule."""
    out = []
    for m, h, dow in re.findall(r"cron:\s*'(\d+) (\d+) \* \* ([\d,-]+)'", (WF / name).read_text()):
        out.append((int(h) * 60 + int(m), dow))
    return out


def test_daily_runs_after_the_mcx_count():
    runs = crons('daily.yml')
    assert runs, 'daily.yml has no schedule'
    for minute, dow in runs:
        assert 30 < minute < 6 * 60, f'daily.yml run at {minute // 60:02d}:{minute % 60:02d} UTC is not after 00:30 UTC'
        assert dow == '2-6', 'Tue-Sat UTC: the morning after Mon-Fri trading days'


def test_freshness_checks_after_the_last_daily_run():
    last = max(m for m, _ in crons('daily.yml'))
    (check, dow), = crons('freshness.yml')
    assert check > last and dow == '2-6'
