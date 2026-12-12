"""Public data loaders: FRED macro and rates series, Kenneth French factor returns.

Downloads are cached under data/raw/ so a pipeline run hits each source once.
Parsers are separate from downloads so they can be tested offline.
"""

from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

import pandas as pd

CACHE = Path("data/raw")
FRED_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={series}"
FRENCH_URL = "https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/ftp/{name}_CSV.zip"
_HEADERS = {"User-Agent": "Mozilla/5.0 (research; github.com/simogenna)"}


def _download(url: str, cache_name: str) -> bytes:
    path = CACHE / cache_name
    if path.exists():
        return path.read_bytes()
    req = urllib.request.Request(url, headers=_HEADERS)
    with urllib.request.urlopen(req, timeout=60) as resp:
        payload = resp.read()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(payload)
    return payload


# ---------- FRED ----------

def parse_fred_csv(text: str) -> pd.Series:
    """Parse a FRED graph CSV (date column + one value column, '.' = missing)."""
    df = pd.read_csv(io.StringIO(text), na_values=["."])
    df.columns = ["date", "value"]
    s = pd.Series(pd.to_numeric(df["value"], errors="coerce").to_numpy(),
                  index=pd.to_datetime(df["date"]), name=None).dropna()
    return s


def fred(series: str) -> pd.Series:
    """Download a FRED series, e.g. 'GS10' (10-year Treasury yield, monthly, %)."""
    text = _download(FRED_URL.format(series=series), f"fred_{series}.csv").decode()
    s = parse_fred_csv(text)
    s.name = series
    return s


def drop_incomplete_month(s: pd.Series, today: pd.Timestamp | None = None) -> pd.Series:
    """Drop the current calendar month from a daily series: it is not finished."""
    today = pd.Timestamp.today().normalize() if today is None else today
    daily = len(s) > 30 and s.index.to_series().diff().median() <= pd.Timedelta(days=5)
    if daily and s.index[-1].to_period("M") == today.to_period("M"):
        return s[s.index.to_period("M") < today.to_period("M")]
    return s


def fred_monthly(series: str, how: str = "last") -> pd.Series:
    """FRED series resampled to month-end, excluding any unfinished month."""
    s = drop_incomplete_month(fred(series))
    out = getattr(s.resample("ME"), how)()
    out.name = series
    return out


# ---------- Kenneth French ----------

def parse_french_csv(text: str) -> pd.DataFrame:
    """Parse the monthly block of a Kenneth French CSV, returns in decimals.

    The files have free-text headers, a monthly table (YYYYMM rows), then
    annual tables. Only the first table is read.
    """
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines)
                 if ln.strip().startswith(",") and any(c.isalpha() for c in ln))
    header = [h.strip() for h in lines[start].split(",")[1:]]
    rows = []
    for ln in lines[start + 1:]:
        parts = [p.strip() for p in ln.split(",")]
        if len(parts[0]) != 6 or not parts[0].isdigit():
            break
        rows.append([parts[0], *parts[1:len(header) + 1]])
    df = pd.DataFrame(rows, columns=["yyyymm", *header])
    df.index = pd.to_datetime(df.pop("yyyymm"), format="%Y%m") + pd.offsets.MonthEnd(0)
    df = df.apply(pd.to_numeric, errors="coerce") / 100.0
    df.index.name = "date"
    return df


def french(name: str) -> pd.DataFrame:
    """Download a Kenneth French dataset, e.g. 'F-F_Research_Data_5_Factors_2x3'."""
    payload = _download(FRENCH_URL.format(name=name), f"french_{name}.zip")
    with zipfile.ZipFile(io.BytesIO(payload)) as zf:
        inner = zf.namelist()[0]
        text = zf.read(inner).decode("latin-1")
    return parse_french_csv(text)


def equity_factors() -> pd.DataFrame:
    """Fama-French five factors plus momentum, monthly, decimals."""
    ff5 = french("F-F_Research_Data_5_Factors_2x3")
    mom = french("F-F_Momentum_Factor")
    mom.columns = ["Mom"]
    return ff5.join(mom, how="inner")
