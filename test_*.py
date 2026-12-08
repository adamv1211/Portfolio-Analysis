import pytest
import numpy as np 
import pandas as pd
from portfolio_data import metrics, dal


def test_sharpe_1tikr(monkeypatch):
    holdings_df = pd.DataFrame({
        "ticker": ["AAA"],
        "weight": [1.0],
    })

    dates = pd.date_range("2026-01-02", periods=3, freq="B")

    returns_df = pd.DataFrame({"AAA": [0.025, 0.075, 0.05]}, index=dates)

    tbill_df = pd.DataFrame({
        "ticker": ["^IRX"] * 3,
        "date": dates,
        "close": np.zeros(3).tolist()
    })

    monkeypatch.setattr(dal, "get_holdings_dat", lambda conn_str, account_id: holdings_df)
    monkeypatch.setattr(metrics, "standard_returns", lambda conn_str, tickers: (returns_df, None))
    monkeypatch.setattr(dal, "get_tbill_13w", lambda conn_str, period: tbill_df)
    result = metrics.sharpe("placeholder_conn_str", account_id=1, period="3y")

    expected = returns_df["AAA"].mean() / returns_df["AAA"].std() * 252 ** 0.5
    assert result == pytest.approx(expected)