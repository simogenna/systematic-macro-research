"""Run every research note on the latest public data.

    python -m smr.pipeline

Downloads FRED and Kenneth French data, runs each note, and writes tables
to results/, charts to docs/ and key numbers to results/summary.json.
GitHub Actions runs this monthly and commits the outputs.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from smr import data
from smr.research import note001, note002, note003


def main(root: str = ".") -> dict:
    factors = data.equity_factors()
    indpro = data.fred_monthly("INDPRO")
    cpi = data.fred_monthly("CPIAUCSL")
    dgs10 = data.fred_monthly("DGS10", how="last")
    tb3 = data.fred_monthly("TB3MS", how="last")

    out = {
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M"),
        "data_through": {
            "factors": str(factors.index[-1].date()),
            "indpro": str(indpro.index[-1].date()),
            "cpi": str(cpi.index[-1].date()),
            "dgs10": str(dgs10.index[-1].date()),
        },
        "note001": note001.run(factors, indpro, cpi, root),
        "note002": note002.run_note(dgs10, tb3, factors["Mkt-RF"], root),
    }
    res = Path(root) / "results"
    n1 = pd.read_csv(res / "001" / "portfolio_returns.csv", index_col=0, parse_dates=True)
    n2 = pd.read_csv(res / "002" / "strategy_returns.csv", index_col=0, parse_dates=True)
    term = note002.build(dgs10, tb3)["excess"]
    out["note003"] = note003.run_note(factors, term, {
        "Regime factor rotation (note 001)": n1[out["note001"]["primary_variant"]],
        "Duration timing (note 002)": n2[out["note002"]["primary_variant"]],
    }, root)
    path = Path(root) / "results" / "summary.json"
    path.write_text(json.dumps(out, indent=2, default=str) + "\n")
    print(json.dumps(out, indent=2, default=str))
    return out


if __name__ == "__main__":
    main()
