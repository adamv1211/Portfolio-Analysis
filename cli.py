import argparse
from portfolio_data import dal, metrics
from models import gbm, jump_diffusion

def _conn_str_check(conn_str: str | None) -> str:
    if not conn_str:
        raise ValueError("Provide conn_str")
    return conn_str

def cmd_get_holdings(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    if args.cashless:
        holdings_df = dal.get_holdings_dat_cashless(conn_str, args.account_id)
    else:
        holdings_df = dal.get_holdings_dat(conn_str, args.account_id)
    print(holdings_df.to_string(index=False))

def cmd_sharpe(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(metrics.sharpe(conn_str, args.account_id, args.period))

def cmd_sortino_discrete(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(metrics.sortino_discrete(conn_str, args.account_id, args.period, args.use_tbill))

def cmd_var_parametric(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(metrics.value_at_risk_parametric(conn_str, args.account_id, args.p, args.T))

def cmd_gbm_discrete(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(gbm.gbm_discrete(conn_str, args.account_id, args.N, args.T))

def cmd_gbm_closed(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(gbm.gbm_closed(conn_str, args.account_id, args.N, args.T, args.graph))

def cmd_jump_diffusion_discrete(args: argparse.Namespace) -> None:
    conn_str = _conn_str_check(args.conn_str)
    print(jump_diffusion.jump_diffusion_discrete(conn_str, args.account_id, args.N, args.T))



def run_cli(conn_str: str | None = None) -> None:
    parser = argparse.ArgumentParser(description = "CLI")
    subparsers = parser.add_subparsers(dest="command", required=True)

    holdings_parser = subparsers.add_parser("holdings", help="Fetch holdings for an account")
    holdings_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    holdings_parser.add_argument("account_id", type=int, help="account id")
    holdings_parser.add_argument("--cashless", action="store_true", help="Holdings with cash excluded")
    holdings_parser.set_defaults(func=cmd_get_holdings)

    sharpe_parser = subparsers.add_parser("sharpe", help="Sharpe ratio for an account")
    sharpe_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    sharpe_parser.add_argument("account_id", type=int, help="account id")
    sharpe_parser.add_argument("--period", default="3y", help="Sets the price history timeframe")
    sharpe_parser.set_defaults(func=cmd_sharpe)

    sortino_discrete_parser = subparsers.add_parser("sortino_discrete", help="Sortino Ratio (Discrete function) for a given account")
    sortino_discrete_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    sortino_discrete_parser.add_argument("account_id", type=int, help="account id")
    sortino_discrete_parser.add_argument("--period", default="3y", help="Sets the price history timeframe")
    sortino_discrete_parser.add_argument("--use_tbill", action="store_true", help="Choose if tbill is used for MAR instead of $0.0")
    sortino_discrete_parser.set_defaults(func=cmd_sortino_discrete)

    var_parametric_parser = subparsers.add_parser("var_parametric", help="VaR (parametric) for given account and p-value")
    var_parametric_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    var_parametric_parser.add_argument("account_id", type=int, help="account id")
    var_parametric_parser.add_argument("--p", type=float, default=0.95, help="p-value, default is 0.95")
    var_parametric_parser.add_argument("--T", type=int, default=252, help="Time horizon in days, default is 252 (1 year of trading days)")
    var_parametric_parser.set_defaults(func=cmd_var_parametric)

    gbm_discrete_parser = subparsers.add_parser("gbm_discrete", help="gbm (discrete) with N simulations and T time steps")
    gbm_discrete_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    gbm_discrete_parser.add_argument("account_id", type=int, help="account id")
    gbm_discrete_parser.add_argument("--N", type=int, default=5000, help="Number of simulations")
    gbm_discrete_parser.add_argument("--T", type=int, default=252, help="Time steps, default is 252 (1 year of trading days)")
    gbm_discrete_parser.set_defaults(func=cmd_gbm_discrete)

    gbm_closed_parser = subparsers.add_parser("gbm_closed", help="gbm (closed form) with N simulations and T time steps")
    gbm_closed_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    gbm_closed_parser.add_argument("account_id", type=int, help="account id")
    gbm_closed_parser.add_argument("--N", type=int, default=5000, help="Number of simulations")
    gbm_closed_parser.add_argument("--T", type=int, default=252, help="Time steps, default is 252 (1 year of trading days)")
    gbm_closed_parser.add_argument("--graph", action="store_true", help="Displays a graph for the function")
    gbm_closed_parser.set_defaults(func=cmd_gbm_closed)

    jump_diffusion_discrete_parser = subparsers.add_parser("jump_diffusion_discrete", help="Jump diffusion (discrete) with N simulations and T time steps")
    jump_diffusion_discrete_parser.add_argument("--conn_str", default=conn_str, help="Postgres connection string")
    jump_diffusion_discrete_parser.add_argument("account_id", type=int, help="account id")
    jump_diffusion_discrete_parser.add_argument("--N", type=int, default=5000, help="Number of simulations")
    jump_diffusion_discrete_parser.add_argument("--T", type=int, default=252, help="Time steps, default is 252 (1 year of trading days)")
    jump_diffusion_discrete_parser.set_defaults(func=cmd_jump_diffusion_discrete)
 

    args = parser.parse_args()
    args.func(args)

    