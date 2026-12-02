import numpy as np
import pandas as pd
import psycopg
from portfolio_data import dal
from cash_drop_util import _cash_drop
from datetime import datetime



def _cashless_wrapper(returns_func, conn_str: str, tickers: list) -> tuple[pd.DataFrame, pd.Series]:
      returns_df, S_0 = returns_func(conn_str, tickers)
      return _cash_drop(returns_df), _cash_drop(S_0)

def _returns(conn_str: str, tickers: list, period : str ="3y") ->pd.DataFrame:  
     time_unit = period[-1]
     time_value = int(period[:-1])
     yesterday = datetime.today() - pd.DateOffset(days=1)
     if time_unit == "y":
        start_date = yesterday - pd.DateOffset(years=time_value)
     elif time_unit == "m":
        start_date = yesterday - pd.DateOffset(months=time_value)
     elif time_unit == "d":
        start_date = yesterday - pd.DateOffset(days=time_value)
     else:
        raise ValueError(f"Error, unsupported period format: {period}")
     returns_start_date = start_date



     with psycopg.connect(conn_str) as conn:
                 with conn.cursor() as cur:
                     ticker_dat_query = """
                             SELECT ticker, date, close
                             FROM prices
                             WHERE ticker = ANY(%s) AND date >= %s
                             ORDER BY date ASC, ticker ASC;
                             """
                     cur.execute(ticker_dat_query, (tickers, returns_start_date))                 
                     ticker_dat_df = pd.DataFrame(cur.fetchall(), columns = [ "ticker", "date", "close"])
     
                     ticker_dat_df["close"] = ticker_dat_df["close"].astype(float)
     
                     ticker_dat_df["date"] = pd.to_datetime(ticker_dat_df["date"])
                     ticker_dat_df_wide = ticker_dat_df.pivot(index="date", columns="ticker", values="close")
     
                     existing_tickers = [t for t in tickers if t in ticker_dat_df_wide.columns]
                     ticker_dat_df_wide = ticker_dat_df_wide[existing_tickers]
                     
                     business_calendar = pd.bdate_range(start= ticker_dat_df_wide.index.min(), end= ticker_dat_df_wide.index.max())
                     ticker_dat_df_wide = ticker_dat_df_wide.ffill()
                     ticker_dat_df_wide = ticker_dat_df_wide.reindex(business_calendar)
                     return ticker_dat_df_wide
def standard_returns(conn_str: str, tickers: list) -> tuple[pd.DataFrame, pd.Series]:
      ticker_dat_df_wide = _returns(conn_str, tickers)
      return ticker_dat_df_wide.pct_change().dropna(how="all"), ticker_dat_df_wide.iloc[-1]

def standard_returns_cashless(conn_str: str, tickers: list):
      returns_df, S_0 = _cashless_wrapper(standard_returns, conn_str, tickers)
      return returns_df, S_0

def log_returns(conn_str: str, tickers: list) -> tuple[pd.DataFrame, pd.Series]:
      ticker_dat_df_wide = _returns(conn_str, tickers)
      return np.log(ticker_dat_df_wide / ticker_dat_df_wide.shift(1)).dropna(how="all"), ticker_dat_df_wide.iloc[-1]

def log_returns_cashless(conn_str: str, tickers: list):
      returns_df, S_0 = _cashless_wrapper(log_returns, conn_str, tickers)
      return returns_df, S_0




def sharpe(conn_str, account_id, period="3y"):
     holdings_df = dal.get_holdings_dat(conn_str, account_id)
     indexed_holdings_df = holdings_df.set_index('ticker')
     standard_returns_df_wide, S_0 = standard_returns(conn_str, holdings_df["ticker"].tolist())

     tbill_13w_dat_df = dal.get_tbill_13w(conn_str, period)
     tbill_13w_dat_df['date'] = pd.to_datetime(tbill_13w_dat_df['date'])
     tbill_13w_dat_df = tbill_13w_dat_df.set_index('date')
     tbill_13w_dat_df = tbill_13w_dat_df.drop(columns=['ticker'])
     
     R_f_daily_df = (1 + (tbill_13w_dat_df['close']/100)) ** (1/252) -1
     
     daily_returns = standard_returns_df_wide.dot(indexed_holdings_df['weight'])

     excess_returns = daily_returns.subtract(R_f_daily_df, axis=0)
     excess_returns = excess_returns.dropna()
  
     E_t = excess_returns.mean()
     sigma_E = excess_returns.std()
     return E_t / sigma_E * 252 ** 0.5


def sortino_discrete(conn_str, account_id, period="3y", use_tbill=True):
     holdings_df = dal.get_holdings_dat(conn_str, account_id)
     indexed_holdings_df = holdings_df.set_index("ticker")
     standard_returns_df_wide, current_prices = standard_returns(conn_str, holdings_df["ticker"].tolist())
     daily_returns = standard_returns_df_wide.dot(indexed_holdings_df["weight"])

     N = len(daily_returns)
     A = len(daily_returns) / int(period[:-1])

     if use_tbill:
          R_f_df = dal.get_tbill_13w(conn_str, period)
          R_f_indexed_df = R_f_df.set_index("date")["close"] / 100
          R_f_daily = pd.Series(daily_returns.index.map(R_f_indexed_df)).ffill().bfill() / A
          R_f_annual = R_f_df["close"].mean() / 100
     else:
          R_f_annual = 0.0
          R_f_daily = R_f_annual / A


     R_p = daily_returns.mean() * A

     downside_deviation = np.sqrt((1/N) * ((np.minimum(0, daily_returns - R_f_daily)) ** 2).sum()) * np.sqrt(A)
     if downside_deviation == 0:
          return np.inf if (R_p - R_f_annual) > 0 else 0.0
     sortino =  (R_p - R_f_annual) / downside_deviation
     
     return sortino


def value_at_risk_parametric(conn_str, account_id, p=0.95, T=252) -> dict:
     holdings_df = dal.get_holdings_dat(conn_str, account_id)
     indexed_holdings_df = holdings_df.set_index('ticker')
     log_returns_df_wide, current_prices = log_returns(conn_str, holdings_df["ticker"].tolist())
     
     #Calculations for z score for given confidence interval p
     q = p if p < 0.5 else 1 - p
     t = (-2.0 * np.log(q)) ** 0.5
     # Coeficients found in "Handbook of Mathematical Functions by Abramowitz and Stegun" Formula 26.2.23, pg. 933 (pdf version)
     z = t - ((2.515517 + 0.802853 * t + 0.010328 * t**2) / (1.0 + 1.432788 * t + 0.189269 * t**2 + 0.001308 * t**3))
     if p <= 0.5:
          z = -z
     print(z)
     
     weighted_returns = log_returns_df_wide.dot(indexed_holdings_df["weight"])
     mu = weighted_returns.mean()
     sigma = weighted_returns.std()
     VaR_percent = -1 * (mu * T + z*sigma*np.sqrt(T))
     VaR_dollar = (np.exp(VaR_percent) -1)* indexed_holdings_df["value"].sum()

     return {
          "VaR_value": abs(VaR_dollar),
          "VaR_dollar": VaR_dollar,
          "VaR_percent": VaR_percent,

     }


 


