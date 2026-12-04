"""CDSL NSE bhavcopy collector: both archive formats, ex-date detection, urls (no network)."""
import datetime as dt
import io
import zipfile

import pytest

from src.live import cdsl_nse_prices as N

NEW_CSV = (
    'TradDt,BizDt,Sgmt,Src,FinInstrmTp,FinInstrmId,ISIN,TckrSymb,SctySrs,XpryDt,FininstrmActlXpryDt,StrkPric,OptnTp,'
    'FinInstrmNm,OpnPric,HghPric,LwPric,ClsPric,LastPric,PrvsClsgPric,UndrlygPric,SttlmPric,OpnIntrst,ChngInOpnIntrst,'
    'TtlTradgVol,TtlTrfVal,TtlNbOfTxsExctd,SsnId,NewBrdLotQty,Rmks,Rsvd1,Rsvd2,Rsvd3,Rsvd4\n'
    '2024-11-29,2024-11-29,CM,NSE,STK,5385,INE216P01012,AAVAS,EQ,,,,,AAVAS,1670.35,1684.30,1662.05,1673.15,1668.25,'
    '1670.35,,1673.05,,,87065,145860172.65,13815,F1,1,,,,,\n'
    '2024-11-29,2024-11-29,CM,NSE,STK,21174,INE736A01011,CDSL,BE,,,,,CDSL,1,1,1,9.0,1,9.0,,1,,,1,1,1,F1,1,,,,,\n'
    '2024-11-29,2024-11-29,CM,NSE,STK,21174,INE736A01011,CDSL,EQ,,,,,CENTRAL DEPO SER (I) LTD,1606.00,1663.90,1600.00,'
    '1639.45,1644.00,1598.25,,1639.45,,,5347934,8773197862.10,153955,F1,1,,,,,\n')
OLD_CSV = (
    'SYMBOL,SERIES,OPEN,HIGH,LOW,CLOSE,LAST,PREVCLOSE,TOTTRDQTY,TOTTRDVAL,TIMESTAMP,TOTALTRADES,ISIN,\n'
    'ABB,EQ,3000,3100,2990,3050,3050,3000,1000,3000000,02-MAY-2023,100,INE117A01022,\n'
    'CDSL,EQ,982,996.8,973.5,990.55,991.3,1005.6,550608,545386240.8,02-MAY-2023,28493,INE736A01011,\n')


def make_zip(name, text):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w') as z:
        z.writestr(name, text)
    return buf.getvalue()


def test_parse_new_format_keeps_cdsl_eq_only():
    r = N.parse_row(make_zip('x.csv', NEW_CSV), dt.date(2024, 11, 29))
    assert r == {'trade_date': '2024-11-29', 'close': 1639.45, 'prev_close': 1598.25, 'volume': 5347934}


def test_parse_old_format():
    r = N.parse_row(make_zip('x.csv', OLD_CSV), dt.date(2023, 5, 2))
    assert r == {'trade_date': '2023-05-02', 'close': 990.55, 'prev_close': 1005.6, 'volume': 550608}


def test_parse_missing_symbol_and_wrong_date():
    assert N.parse_row(make_zip('x.csv', OLD_CSV.replace('CDSL,EQ', 'XXXX,EQ')), dt.date(2023, 5, 2)) is None
    with pytest.raises(ValueError):
        N.parse_row(make_zip('x.csv', OLD_CSV), dt.date(2023, 5, 3))


def test_urls_switch_format_on_2024_07_08():
    assert N.file_and_url(dt.date(2024, 7, 8))[1] == \
        'https://nsearchives.nseindia.com/content/cm/BhavCopy_NSE_CM_0_0_0_20240708_F_0000.csv.zip'
    assert N.file_and_url(dt.date(2024, 7, 5)) == (
        'cm05JUL2024bhav.csv.zip',
        'https://nsearchives.nseindia.com/content/historical/EQUITIES/2024/JUL/cm05JUL2024bhav.csv.zip')


def _row(d, close, prev):
    return {'trade_date': d, 'close': close, 'prev_close': prev, 'volume': 1, 'source_file': 'f', 'source_url': 'u'}


def test_ex_date_detected_once_with_ratio():
    rows = [_row('2024-08-21', 1700.0, 1690.0), _row('2024-08-22', 1720.0, 1700.0),
            _row('2024-08-23', 1736.0, 1720.0), _row('2024-08-26', 868.0, 1736.0 / 2),   # bonus 1:1
            _row('2024-08-27', 870.0, 868.0)]
    ex = N.find_ex_dates(rows)
    assert [e['ex_date'] for e in ex] == ['2024-08-26']
    assert ex[0]['ratio'] == pytest.approx(2.0) and ex[0]['prior_close'] == 1736.0


def test_unadjusted_prev_close_price_break_detected():
    # 23 Aug 2024 shape: NSE prev_close equals the prior close (unadjusted) but the price halves
    ex = N.find_ex_dates([_row('2024-08-22', 2898.1, 2866.1), _row('2024-08-23', 1568.5, 2898.1)])
    assert [(e['ex_date'], e['method']) for e in ex] == [('2024-08-23', 'close_break')]
    assert ex[0]['ratio'] == pytest.approx(2898.1 / 1568.5)


def test_normal_moves_are_not_ex_dates():
    assert N.find_ex_dates([_row('a', 100.0, 99.0), _row('b', 100.9, 100.0)]) == []


def test_collect_uses_cache_and_skips_weekend(tmp_path, monkeypatch):
    name, _ = N.file_and_url(dt.date(2023, 5, 2))             # Tuesday: cached zip
    (tmp_path / name).write_bytes(make_zip('x.csv', OLD_CSV))
    for day in (29, 30, 1):                                    # Sat, Sun, Mon: cached closed-day markers
        m = dt.date(2023, 4 if day > 1 else 5, day)
        (tmp_path / (N.file_and_url(m)[0] + '.404')).write_text('')
    monkeypatch.setattr(N, 'fetch', lambda url, retries=2: pytest.fail('network used: ' + url))
    rows = N.collect(dt.date(2023, 4, 29), dt.date(2023, 5, 2), str(tmp_path))      # Sat, Sun, Mon, Tue
    assert [r['trade_date'] for r in rows] == ['2023-05-02']
    assert rows[0]['source_file'] == name and rows[0]['source_url'].endswith('/2023/MAY/' + name)
