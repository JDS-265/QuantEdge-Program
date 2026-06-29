import streamlit as st
import pandas as pd
import numpy as np
import yfinance as yf
import plotly.express as px
from io import BytesIO
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter


# ==================================================
# SETTINGS
# ==================================================

TICKERS = [
    "AAPL", "MSFT", "NVDA", "GOOGL", "AMZN",
    "META", "TSLA", "CRWD", "PLTR", "AMD",
    "AVGO", "NFLX", "JPM", "V", "MA",
    "UNH", "COST", "WMT", "HD", "XOM"
]

BENCHMARKS = ["SPY", "QQQ"]


# ==================================================
# DATA
# ==================================================

@st.cache_data(ttl=3600)
def download_data(tickers, start_date):
    data = yf.download(
        tickers,
        start=start_date,
        auto_adjust=True,
        progress=False
    )

    prices = data["Close"].reset_index()

    prices_long = prices.melt(
        id_vars="Date",
        var_name="Ticker",
        value_name="Price"
    )

    return prices_long.dropna().sort_values(["Ticker", "Date"])


# ==================================================
# SIGNALS
# ==================================================

def create_signals(df):
    df = df.copy()

    df["Daily_Return"] = df.groupby("Ticker")["Price"].pct_change()

    df["Momentum_3M"] = df.groupby("Ticker")["Price"].pct_change(63)
    df["Momentum_6M"] = df.groupby("Ticker")["Price"].pct_change(126)
    df["Momentum_12M"] = df.groupby("Ticker")["Price"].pct_change(252)

    df["Composite_Momentum"] = (
        0.4 * df["Momentum_3M"] +
        0.3 * df["Momentum_6M"] +
        0.3 * df["Momentum_12M"]
    )

    df["Volatility_60D"] = (
        df.groupby("Ticker")["Daily_Return"]
        .rolling(60)
        .std()
        .reset_index(level=0, drop=True)
    )

    df["Sharpe_Proxy"] = df["Composite_Momentum"] / df["Volatility_60D"]

    df["SMA200"] = (
        df.groupby("Ticker")["Price"]
        .rolling(200)
        .mean()
        .reset_index(level=0, drop=True)
    )

    df["Trend_Filter"] = df["Price"] > df["SMA200"]

    return df.dropna()


def add_relative_strength(df, spy_prices):
    spy = spy_prices.copy()
    spy["SPY_Return_12M"] = spy["Price"].pct_change(252)
    spy = spy[["Date", "SPY_Return_12M"]]

    df = df.merge(spy, on="Date", how="left")
    df["Relative_Strength"] = df["Momentum_12M"] - df["SPY_Return_12M"]

    return df.dropna()


def zscore_by_date(df, column):
    return df.groupby("Date")[column].transform(
        lambda x: (x - x.mean()) / x.std() if x.std() != 0 else 0
    )


def create_score(df):
    df = df.copy()

    df["Momentum_Z"] = zscore_by_date(df, "Composite_Momentum")
    df["Sharpe_Z"] = zscore_by_date(df, "Sharpe_Proxy")
    df["RS_Z"] = zscore_by_date(df, "Relative_Strength")

    df["Edge_Score"] = (
        0.40 * df["Momentum_Z"] +
        0.30 * df["Sharpe_Z"] +
        0.30 * df["RS_Z"]
    )

    return df


# ==================================================
# REBALANCING
# ==================================================

def add_rebalance_dates(df, rebalance_frequency):
    df = df.copy()

    df["Date"] = pd.to_datetime(df["Date"])

    if rebalance_frequency == "Daily":
        df["Rebalance_Date"] = df["Date"]

    elif rebalance_frequency == "Monthly":
        df["Rebalance_Date"] = df["Date"].dt.to_period("M").dt.to_timestamp()

    elif rebalance_frequency == "Quarterly":
        df["Rebalance_Date"] = df["Date"].dt.to_period("Q").dt.to_timestamp()

    else:
        df["Rebalance_Date"] = df["Date"]

    return df


# ==================================================
# BACKTEST WITH REBALANCING, WEIGHTS AND COSTS
# ==================================================

def run_backtest(
    df,
    portfolio_size=5,
    manual_portfolio=None,
    apply_trend_filter=True,
    rebalance_frequency="Monthly",
    weighting_method="Equal Weight",
    transaction_cost=0.001
):
    df = df.copy()
    df["Date"] = pd.to_datetime(df["Date"])

    df = add_rebalance_dates(df, rebalance_frequency)

    df["Rank"] = df.groupby("Date")["Edge_Score"].rank(ascending=False)
    df["Next_Return"] = df.groupby("Ticker")["Daily_Return"].shift(-1)

    rebalance_dates = (
        df.groupby("Rebalance_Date")["Date"]
        .min()
        .dropna()
        .tolist()
    )

    positions_history = []
    current_holdings = []

    for date in sorted(df["Date"].unique()):
        daily_data = df[df["Date"] == date].copy()

        if date in rebalance_dates:
            if manual_portfolio and len(manual_portfolio) > 0:
                selected = daily_data[daily_data["Ticker"].isin(manual_portfolio)].copy()
            else:
                selected = daily_data[daily_data["Rank"] <= portfolio_size].copy()

            if apply_trend_filter:
                selected = selected[selected["Trend_Filter"] == True]

            current_holdings = selected["Ticker"].tolist()

        daily_data["Position"] = daily_data["Ticker"].isin(current_holdings).astype(int)
        positions_history.append(daily_data)

    df = pd.concat(positions_history, ignore_index=True)

    df["Weight"] = 0.0

    for date in df["Date"].unique():
        daily = df[(df["Date"] == date) & (df["Position"] == 1)].copy()

        if daily.empty:
            continue

        if weighting_method == "Equal Weight":
            weights = pd.Series(1 / len(daily), index=daily.index)

        elif weighting_method == "Edge Score Weight":
            positive_edges = daily["Edge_Score"].clip(lower=0)

            if positive_edges.sum() == 0:
                weights = pd.Series(1 / len(daily), index=daily.index)
            else:
                weights = positive_edges / positive_edges.sum()

        else:
            weights = pd.Series(1 / len(daily), index=daily.index)

        df.loc[daily.index, "Weight"] = weights

    weight_pivot = df.pivot(
        index="Date",
        columns="Ticker",
        values="Weight"
    ).fillna(0)

    returns_pivot = df.pivot(
        index="Date",
        columns="Ticker",
        values="Next_Return"
    ).fillna(0)

    turnover = weight_pivot.diff().abs().sum(axis=1).fillna(0)
    trading_cost = turnover * transaction_cost

    gross_returns = (weight_pivot * returns_pivot).sum(axis=1)
    net_returns = gross_returns - trading_cost

    portfolio_returns = net_returns.dropna()

    df = df.merge(
        turnover.rename("Daily_Turnover"),
        left_on="Date",
        right_index=True,
        how="left"
    )

    df = df.merge(
        trading_cost.rename("Trading_Cost"),
        left_on="Date",
        right_index=True,
        how="left"
    )

    df["Strategy_Return"] = df["Weight"] * df["Next_Return"]

    return portfolio_returns, df

    # --------------------------------------------------
    # Create target positions only on rebalance dates
    # --------------------------------------------------

    rebalance_dates = (
        df.groupby("Rebalance_Date")["Date"]
        .min()
        .dropna()
        .tolist()
    )

    df["Target_Position"] = 0

    for date in rebalance_dates:
        daily_data = df[df["Date"] == date].copy()

        if daily_data.empty:
            continue

        if manual_portfolio and len(manual_portfolio) > 0:
            selected = daily_data[daily_data["Ticker"].isin(manual_portfolio)].copy()
        else:
            selected = daily_data[daily_data["Rank"] <= portfolio_size].copy()

        if apply_trend_filter:
            selected = selected[selected["Trend_Filter"] == True]

        df.loc[
            (df["Date"] == date) &
            (df["Ticker"].isin(selected["Ticker"])),
            "Target_Position"
        ] = 1

    # --------------------------------------------------
    # Carry positions forward between rebalance dates
    # --------------------------------------------------

    positions = df.pivot(
        index="Date",
        columns="Ticker",
        values="Target_Position"
    ).fillna(0)

    positions = positions.replace(0, np.nan).ffill().fillna(0)

    # Reset positions only when new rebalance happens
    actual_positions = positions.copy()

    for i in range(1, len(actual_positions)):
        current_date = actual_positions.index[i]

        if current_date not in rebalance_dates:
            actual_positions.iloc[i] = actual_positions.iloc[i - 1]

    df_positions = actual_positions.reset_index().melt(
        id_vars="Date",
        var_name="Ticker",
        value_name="Position"
    )

    df = df.drop(columns=["Target_Position"], errors="ignore")
    df = df.merge(df_positions, on=["Date", "Ticker"], how="left")
    df["Position"] = df["Position"].fillna(0)

    # --------------------------------------------------
    # Calculate weights
    # --------------------------------------------------

    df["Weight"] = 0.0

    for date in df["Date"].unique():
        daily = df[(df["Date"] == date) & (df["Position"] == 1)].copy()

        if daily.empty:
            continue

        if weighting_method == "Equal Weight":
            weights = pd.Series(
                1 / len(daily),
                index=daily.index
            )

        elif weighting_method == "Edge Score Weight":
            positive_edges = daily["Edge_Score"].clip(lower=0)

            if positive_edges.sum() == 0:
                weights = pd.Series(
                    1 / len(daily),
                    index=daily.index
                )
            else:
                weights = positive_edges / positive_edges.sum()

        else:
            weights = pd.Series(
                1 / len(daily),
                index=daily.index
            )

        df.loc[daily.index, "Weight"] = weights

    # --------------------------------------------------
    # Transaction costs
    # --------------------------------------------------

    weight_pivot = df.pivot(
        index="Date",
        columns="Ticker",
        values="Weight"
    ).fillna(0)

    turnover = weight_pivot.diff().abs().sum(axis=1).fillna(0)
    trading_cost = turnover * transaction_cost

    returns_pivot = df.pivot(
        index="Date",
        columns="Ticker",
        values="Next_Return"
    )

    gross_returns = (weight_pivot * returns_pivot).sum(axis=1)
    net_returns = gross_returns - trading_cost

    portfolio_returns = net_returns.dropna()

    df = df.merge(
        turnover.rename("Daily_Turnover"),
        left_on="Date",
        right_index=True,
        how="left"
    )

    df = df.merge(
        trading_cost.rename("Trading_Cost"),
        left_on="Date",
        right_index=True,
        how="left"
    )

    df["Strategy_Return"] = df["Weight"] * df["Next_Return"]

    return portfolio_returns, df


def calculate_current_weights(current_holdings):
    holdings = current_holdings.copy()

    if holdings.empty:
        holdings["Weight"] = np.nan
        return holdings

    holdings = holdings[holdings["Position"] == 1].copy()
    holdings = holdings[holdings["Weight"] > 0].copy()

    return holdings


def calculate_turnover(final_data):
    turnover_df = (
        final_data[["Date", "Daily_Turnover", "Trading_Cost"]]
        .drop_duplicates()
        .dropna()
        .copy()
    )

    average_turnover = turnover_df["Daily_Turnover"].mean()

    positions = final_data.pivot(
        index="Date",
        columns="Ticker",
        values="Position"
    ).fillna(0)

    previous_positions = positions.shift(1).fillna(0).iloc[-1]
    current_positions = positions.iloc[-1]

    added = current_positions[
        (current_positions == 1) & (previous_positions == 0)
    ].index.tolist()

    removed = current_positions[
        (current_positions == 0) & (previous_positions == 1)
    ].index.tolist()

    return turnover_df, average_turnover, added, removed


# ==================================================
# METRICS
# ==================================================

def calculate_metrics(returns):
    returns = returns.dropna()

    cumulative_return = (1 + returns).cumprod() - 1
    total_return = cumulative_return.iloc[-1]

    days = (returns.index.max() - returns.index.min()).days
    years = days / 365.25

    cagr = (1 + total_return) ** (1 / years) - 1 if years > 0 else np.nan

    annual_return = returns.mean() * 252
    annual_volatility = returns.std() * np.sqrt(252)

    sharpe_ratio = annual_return / annual_volatility if annual_volatility != 0 else np.nan

    downside_returns = returns[returns < 0]
    downside_volatility = downside_returns.std() * np.sqrt(252)

    sortino_ratio = annual_return / downside_volatility if downside_volatility != 0 else np.nan

    running_max = cumulative_return.cummax()
    drawdown = cumulative_return - running_max
    max_drawdown = drawdown.min()

    calmar_ratio = cagr / abs(max_drawdown) if max_drawdown != 0 else np.nan

    return {
        "cumulative_return": cumulative_return,
        "drawdown": drawdown,
        "annual_return": annual_return,
        "annual_volatility": annual_volatility,
        "sharpe_ratio": sharpe_ratio,
        "sortino_ratio": sortino_ratio,
        "calmar_ratio": calmar_ratio,
        "max_drawdown": max_drawdown,
        "total_return": total_return,
        "cagr": cagr
    }


def calculate_benchmark_returns(prices):
    benchmark_prices = prices.pivot(
        index="Date",
        columns="Ticker",
        values="Price"
    )

    benchmark_returns = benchmark_prices.pct_change().dropna()
    benchmark_cumulative = (1 + benchmark_returns).cumprod() - 1

    return benchmark_returns, benchmark_cumulative


def calculate_benchmark_cagr(benchmark_cumulative):
    output = {}

    for col in benchmark_cumulative.columns:
        total_return = benchmark_cumulative[col].iloc[-1]
        days = (benchmark_cumulative.index.max() - benchmark_cumulative.index.min()).days
        years = days / 365.25

        output[col] = (1 + total_return) ** (1 / years) - 1 if years > 0 else np.nan

    return output


def calculate_rolling_metrics(returns, window=60):
    rolling_volatility = returns.rolling(window).std() * np.sqrt(252)

    rolling_sharpe = (
        returns.rolling(window).mean() /
        returns.rolling(window).std()
    ) * np.sqrt(252)

    return rolling_volatility, rolling_sharpe


def create_strategy_vs_benchmark(strategy_cum, benchmark_cum):
    comparison = pd.DataFrame(index=strategy_cum.index)
    comparison["Strategy"] = strategy_cum

    for col in benchmark_cum.columns:
        comparison[col] = benchmark_cum[col]

    return comparison.dropna()


def calculate_monthly_returns(returns):
    monthly_returns = (1 + returns).resample("ME").prod() - 1

    monthly_table = monthly_returns.to_frame(name="Return")
    monthly_table["Year"] = monthly_table.index.year
    monthly_table["Month"] = monthly_table.index.strftime("%b")

    month_order = [
        "Jan", "Feb", "Mar", "Apr", "May", "Jun",
        "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
    ]

    monthly_pivot = monthly_table.pivot(
        index="Year",
        columns="Month",
        values="Return"
    )

    return monthly_pivot.reindex(columns=month_order)


def calculate_correlation(prices):
    pivot_prices = prices.pivot(
        index="Date",
        columns="Ticker",
        values="Price"
    )

    return pivot_prices.pct_change().corr()


def calculate_individual_performance(prices):
    pivot_prices = prices.pivot(
        index="Date",
        columns="Ticker",
        values="Price"
    )

    return pivot_prices / pivot_prices.iloc[0] - 1


def calculate_stock_volatility(prices):
    pivot_prices = prices.pivot(
        index="Date",
        columns="Ticker",
        values="Price"
    )

    returns = pivot_prices.pct_change()
    volatility = returns.std() * np.sqrt(252)

    return pd.DataFrame({
        "Ticker": volatility.index,
        "Annual Volatility": volatility.values
    }).sort_values("Annual Volatility")


# ==================================================
# MONTE CARLO
# ==================================================

def monte_carlo_simulation(returns, simulations=5000, days=252):
    returns = returns.dropna()

    mean_return = returns.mean()
    std_return = returns.std()

    simulated_paths = np.zeros((days, simulations))

    for sim in range(simulations):
        random_returns = np.random.normal(mean_return, std_return, days)
        simulated_paths[:, sim] = (1 + random_returns).cumprod() - 1

    final_returns = simulated_paths[-1, :]

    summary = {
        "Expected Final Return": np.mean(final_returns),
        "Median Final Return": np.percentile(final_returns, 50),
        "5th Percentile": np.percentile(final_returns, 5),
        "95th Percentile": np.percentile(final_returns, 95),
        "Probability of Loss": np.mean(final_returns < 0)
    }

    simulation_df = pd.DataFrame(simulated_paths)

    return simulation_df, pd.DataFrame(
        summary.items(),
        columns=["Metric", "Value"]
    )


# ==================================================
# EXCEL
# ==================================================

def format_excel_sheet(worksheet):
    for cell in worksheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = PatternFill(
            start_color="1F4E78",
            end_color="1F4E78",
            fill_type="solid"
        )
        cell.alignment = Alignment(horizontal="center")

    worksheet.freeze_panes = "A2"

    for column_cells in worksheet.columns:
        max_length = 0
        column_letter = get_column_letter(column_cells[0].column)

        for cell in column_cells:
            if cell.value is not None:
                max_length = max(max_length, len(str(cell.value)))

        worksheet.column_dimensions[column_letter].width = max_length + 2


def convert_to_excel(
    summary_df,
    current_holdings,
    professional_ranking,
    strategy_performance,
    benchmark_comparison,
    monthly_returns,
    rolling_metrics,
    correlation,
    individual_perf,
    volatility_df,
    final_data,
    monte_carlo_summary,
    turnover_df
):
    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Executive Summary", index=False)
        current_holdings.to_excel(writer, sheet_name="Current Holdings", index=False)
        professional_ranking.to_excel(writer, sheet_name="Professional Ranking", index=False)
        strategy_performance.to_excel(writer, sheet_name="Strategy Performance", index=False)
        benchmark_comparison.to_excel(writer, sheet_name="Strategy vs Benchmark")
        monthly_returns.to_excel(writer, sheet_name="Monthly Returns")
        rolling_metrics.to_excel(writer, sheet_name="Rolling Metrics")
        monte_carlo_summary.to_excel(writer, sheet_name="Monte Carlo Summary", index=False)
        turnover_df.to_excel(writer, sheet_name="Turnover", index=False)
        correlation.to_excel(writer, sheet_name="Correlation Matrix")
        individual_perf.to_excel(writer, sheet_name="Individual Performance")
        volatility_df.to_excel(writer, sheet_name="Volatility Ranking", index=False)
        final_data.to_excel(writer, sheet_name="Model Data", index=False)

        workbook = writer.book

        for sheet_name in workbook.sheetnames:
            worksheet = workbook[sheet_name]
            format_excel_sheet(worksheet)

    return output.getvalue()


# ==================================================
# PLOTLY
# ==================================================

def plot_line(df, title, yaxis_title="Return"):
    fig = px.line(
        df,
        title=title,
        labels={
            "value": yaxis_title,
            "Date": "Date",
            "variable": "Asset"
        }
    )

    fig.update_layout(
        template="plotly_dark",
        height=520,
        legend_title_text="",
        hovermode="x unified"
    )

    return fig


def plot_correlation_heatmap(correlation):
    fig = px.imshow(
        correlation,
        text_auto=".2f",
        aspect="auto",
        title="Correlation Heatmap"
    )

    fig.update_layout(
        template="plotly_dark",
        height=650
    )

    return fig


def plot_allocation_pie(current_holdings):
    allocation = current_holdings.copy()
    allocation = allocation[allocation["Weight"] > 0]

    fig = px.pie(
        allocation,
        names="Ticker",
        values="Weight",
        title="Portfolio Allocation by Weight",
        hole=0.35
    )

    fig.update_layout(template="plotly_dark", height=500)

    return fig


def plot_monte_carlo(simulation_df):
    sample = simulation_df.iloc[:, :100]

    fig = px.line(
        sample,
        title="Monte Carlo Simulation - 100 Sample Paths"
    )

    fig.update_layout(
        template="plotly_dark",
        height=520,
        showlegend=False,
        yaxis_title="Simulated Return"
    )

    return fig


# ==================================================
# STREAMLIT APP
# ==================================================

st.set_page_config(
    page_title="Quant Dashboard",
    layout="wide"
)

st.title("Quant Dashboard")
st.write(
    "Multi-factor momentum, relative strength, risk-adjusted ranking, trend filter, rebalancing, transaction costs and benchmark comparison."
)

st.sidebar.header("Model Settings")

start_date = st.sidebar.date_input(
    "Start Date",
    value=pd.to_datetime("2023-01-01")
)

selected_tickers = st.sidebar.multiselect(
    "Analysis Universe",
    options=TICKERS,
    default=TICKERS
)

portfolio_mode = st.sidebar.radio(
    "Portfolio Selection Mode",
    ["Automatic Model Selection", "Manual Portfolio Selection"]
)

apply_trend_filter = st.sidebar.checkbox(
    "Apply SMA200 Trend Filter",
    value=True
)

if portfolio_mode == "Automatic Model Selection":
    portfolio_size = st.sidebar.slider(
        "Portfolio Size",
        min_value=3,
        max_value=max(3, len(selected_tickers)),
        value=min(5, len(selected_tickers)),
        step=1
    )
    manual_portfolio = []
else:
    manual_portfolio = st.sidebar.multiselect(
        "Choose Portfolio Stocks",
        options=selected_tickers,
        default=selected_tickers[:5]
    )
    portfolio_size = len(manual_portfolio)

rebalance_frequency = st.sidebar.selectbox(
    "Rebalance Frequency",
    ["Daily", "Monthly", "Quarterly"],
    index=1
)

weighting_method = st.sidebar.selectbox(
    "Weighting Method",
    ["Equal Weight", "Edge Score Weight"],
    index=0
)

transaction_cost = st.sidebar.slider(
    "Transaction Cost per Turnover",
    min_value=0.0000,
    max_value=0.0050,
    value=0.0010,
    step=0.0005,
    format="%.4f"
)

simulations = st.sidebar.slider(
    "Monte Carlo Simulations",
    min_value=1000,
    max_value=10000,
    value=5000,
    step=1000
)

if len(selected_tickers) < 5:
    st.warning("Please select at least 5 stocks. Quant ranking works better with a larger universe.")

elif portfolio_mode == "Manual Portfolio Selection" and len(manual_portfolio) == 0:
    st.warning("Please choose at least one stock for the manual portfolio.")

else:
    if st.button("Run Model"):

        all_tickers = selected_tickers + BENCHMARKS

        all_prices = download_data(all_tickers, start_date)

        stock_prices = all_prices[all_prices["Ticker"].isin(selected_tickers)]
        benchmark_prices = all_prices[all_prices["Ticker"].isin(BENCHMARKS)]

        spy_prices = benchmark_prices[benchmark_prices["Ticker"] == "SPY"].copy()

        signals = create_signals(stock_prices)
        signals = add_relative_strength(signals, spy_prices)
        scored_data = create_score(signals)

        portfolio_returns, final_data = run_backtest(
            scored_data,
            portfolio_size=portfolio_size,
            manual_portfolio=manual_portfolio,
            apply_trend_filter=apply_trend_filter,
            rebalance_frequency=rebalance_frequency,
            weighting_method=weighting_method,
            transaction_cost=transaction_cost
        )

        metrics = calculate_metrics(portfolio_returns)
        cumulative_returns = metrics["cumulative_return"]
        drawdown = metrics["drawdown"]

        rolling_volatility, rolling_sharpe = calculate_rolling_metrics(portfolio_returns)

        benchmark_returns, benchmark_cumulative = calculate_benchmark_returns(benchmark_prices)

        benchmark_comparison = create_strategy_vs_benchmark(
            cumulative_returns,
            benchmark_cumulative
        )

        benchmark_cagr = calculate_benchmark_cagr(benchmark_cumulative)

        monthly_returns = calculate_monthly_returns(portfolio_returns)

        latest_date = final_data["Date"].max()

        latest_scores = final_data[final_data["Date"] == latest_date].sort_values(
            "Edge_Score",
            ascending=False
        )

        current_holdings = latest_scores[latest_scores["Position"] == 1][
            [
                "Date",
                "Ticker",
                "Price",
                "Composite_Momentum",
                "Relative_Strength",
                "Sharpe_Proxy",
                "SMA200",
                "Trend_Filter",
                "Edge_Score",
                "Rank",
                "Position",
                "Weight"
            ]
        ].copy()

        current_holdings = calculate_current_weights(current_holdings)

        professional_ranking = latest_scores[
            [
                "Ticker",
                "Price",
                "Momentum_3M",
                "Momentum_6M",
                "Momentum_12M",
                "Composite_Momentum",
                "Relative_Strength",
                "Volatility_60D",
                "Sharpe_Proxy",
                "SMA200",
                "Trend_Filter",
                "Momentum_Z",
                "Sharpe_Z",
                "RS_Z",
                "Edge_Score",
                "Rank",
                "Position",
                "Weight"
            ]
        ].copy()

        percent_cols = [
            "Momentum_3M",
            "Momentum_6M",
            "Momentum_12M",
            "Composite_Momentum",
            "Relative_Strength",
            "Volatility_60D"
        ]

        for col in percent_cols:
            professional_ranking[col] = professional_ranking[col] * 100

        professional_ranking = professional_ranking.rename(
            columns={
                "Momentum_3M": "Momentum 3M (%)",
                "Momentum_6M": "Momentum 6M (%)",
                "Momentum_12M": "Momentum 12M (%)",
                "Composite_Momentum": "Composite Momentum (%)",
                "Relative_Strength": "Relative Strength vs SPY (%)",
                "Volatility_60D": "Volatility 60D (%)",
                "Sharpe_Proxy": "Sharpe Proxy",
                "Edge_Score": "Edge Score"
            }
        )

        for col in professional_ranking.select_dtypes(include="number").columns:
            professional_ranking[col] = professional_ranking[col].round(4)

        strategy_performance = pd.DataFrame({
            "Date": portfolio_returns.index,
            "Strategy_Return": portfolio_returns.values,
            "Cumulative_Return": cumulative_returns.values,
            "Drawdown": drawdown.values
        })

        rolling_metrics = pd.DataFrame({
            "Rolling Volatility": rolling_volatility,
            "Rolling Sharpe": rolling_sharpe
        })

        correlation = calculate_correlation(stock_prices)
        individual_perf = calculate_individual_performance(stock_prices)
        volatility_df = calculate_stock_volatility(stock_prices)

        monte_carlo_paths, monte_carlo_summary = monte_carlo_simulation(
            portfolio_returns,
            simulations=simulations,
            days=252
        )

        turnover_df, average_turnover, added, removed = calculate_turnover(final_data)

        total_cost = turnover_df["Trading_Cost"].sum() if not turnover_df.empty else 0

        spy_return = benchmark_comparison["SPY"].iloc[-1] if "SPY" in benchmark_comparison.columns else np.nan
        qqq_return = benchmark_comparison["QQQ"].iloc[-1] if "QQQ" in benchmark_comparison.columns else np.nan
        strategy_total_return = metrics["total_return"]

        strategy_alpha_spy = metrics["cagr"] - benchmark_cagr.get("SPY", np.nan)
        strategy_alpha_qqq = metrics["cagr"] - benchmark_cagr.get("QQQ", np.nan)

        summary_df = pd.DataFrame({
            "Metric": [
                "Portfolio Mode",
                "Portfolio Size",
                "Trend Filter Active",
                "Rebalance Frequency",
                "Weighting Method",
                "Transaction Cost",
                "Total Estimated Trading Cost",
                "Annual Return",
                "CAGR",
                "SPY CAGR",
                "QQQ CAGR",
                "Alpha vs SPY",
                "Alpha vs QQQ",
                "Annual Volatility",
                "Sharpe Ratio",
                "Sortino Ratio",
                "Calmar Ratio",
                "Max Drawdown",
                "Strategy Total Return",
                "SPY Total Return",
                "QQQ Total Return",
                "Average Turnover",
                "Top Ranked Stock",
                "Number of Current Holdings"
            ],
            "Value": [
                portfolio_mode,
                portfolio_size,
                apply_trend_filter,
                rebalance_frequency,
                weighting_method,
                transaction_cost,
                total_cost,
                metrics["annual_return"],
                metrics["cagr"],
                benchmark_cagr.get("SPY", np.nan),
                benchmark_cagr.get("QQQ", np.nan),
                strategy_alpha_spy,
                strategy_alpha_qqq,
                metrics["annual_volatility"],
                metrics["sharpe_ratio"],
                metrics["sortino_ratio"],
                metrics["calmar_ratio"],
                metrics["max_drawdown"],
                strategy_total_return,
                spy_return,
                qqq_return,
                average_turnover,
                latest_scores.iloc[0]["Ticker"],
                len(current_holdings)
            ]
        })

        page1, page2, page3, page4, page5 = st.tabs(
            [
                "Overview",
                "Portfolio",
                "Risk & Simulation",
                "Market Analysis",
                "Export"
            ]
        )

        with page1:
            st.subheader("Performance Metrics")

            col1, col2, col3, col4 = st.columns(4)

            col1.metric("Annual Return", f"{metrics['annual_return']:.2%}")
            col2.metric("CAGR", f"{metrics['cagr']:.2%}")
            col3.metric("Sharpe Ratio", f"{metrics['sharpe_ratio']:.2f}")
            col4.metric("Max Drawdown", f"{metrics['max_drawdown']:.2%}")

            col5, col6, col7, col8 = st.columns(4)

            col5.metric("Annual Volatility", f"{metrics['annual_volatility']:.2%}")
            col6.metric("Sortino Ratio", f"{metrics['sortino_ratio']:.2f}")
            col7.metric("Calmar Ratio", f"{metrics['calmar_ratio']:.2f}")
            col8.metric("Current Holdings", len(current_holdings))

            st.subheader("Benchmark Comparison")

            b1, b2, b3, b4 = st.columns(4)

            b1.metric("Strategy Total Return", f"{strategy_total_return:.2%}")
            b2.metric("SPY Total Return", f"{spy_return:.2%}")
            b3.metric("QQQ Total Return", f"{qqq_return:.2%}")
            b4.metric("Alpha vs SPY", f"{strategy_alpha_spy:.2%}")

            st.info(
                f"""
                **Backtest settings:**  
                Rebalance frequency: **{rebalance_frequency}**  
                Weighting method: **{weighting_method}**  
                Transaction cost per turnover: **{transaction_cost:.4%}**
                """
            )

            st.plotly_chart(
                plot_line(benchmark_comparison, "Strategy vs SPY vs QQQ", "Cumulative Return"),
                width="stretch"
            )

        with page2:
            st.subheader("Current Holdings and Weights")

            st.info(
                """
                **Portfolio selection:**  
                In Automatic Model Selection, the dashboard chooses the Top N stocks with the highest Edge Score.  
                In Manual Portfolio Selection, you choose the stocks directly from the sidebar.

                Weighting can be equal-weighted or based on positive Edge Scores.
                """
            )

            holdings_display = current_holdings.copy()

            if "Weight" in holdings_display.columns:
                holdings_display["Weight"] = holdings_display["Weight"].map("{:.2%}".format)

            st.dataframe(holdings_display)

            if not current_holdings.empty:
                st.plotly_chart(
                    plot_allocation_pie(current_holdings),
                    width="stretch"
                )

            st.subheader("Professional Ranking")
            st.dataframe(professional_ranking)

            st.subheader("Turnover and Costs")

            t1, t2, t3, t4 = st.columns(4)

            t1.metric("Average Daily Turnover", f"{average_turnover:.2%}")
            t2.metric("Total Trading Cost", f"{total_cost:.2%}")
            t3.metric("Stocks Added", len(added))
            t4.metric("Stocks Removed", len(removed))

            st.info(
                """
                **Turnover explanation:**  
                Turnover measures how much the portfolio changes over time.  
                Higher turnover usually means more trading, higher transaction costs, more slippage and higher execution risk.
                """
            )

            st.write("Added:", added if added else "None")
            st.write("Removed:", removed if removed else "None")

        with page3:
            st.subheader("Cumulative Strategy Return")
            st.plotly_chart(
                plot_line(cumulative_returns.to_frame("Strategy"), "Cumulative Strategy Return", "Cumulative Return"),
                width="stretch"
            )

            st.subheader("Drawdown")
            st.plotly_chart(
                plot_line(drawdown.to_frame("Drawdown"), "Strategy Drawdown", "Drawdown"),
                width="stretch"
            )

            st.subheader("Rolling Volatility")
            st.plotly_chart(
                plot_line(rolling_volatility.to_frame("Rolling Volatility"), "Rolling Volatility", "Volatility"),
                width="stretch"
            )

            st.subheader("Rolling Sharpe")
            st.plotly_chart(
                plot_line(rolling_sharpe.to_frame("Rolling Sharpe"), "Rolling Sharpe", "Sharpe Ratio"),
                width="stretch"
            )

            st.subheader("Monte Carlo Simulation")

            mc1, mc2, mc3, mc4, mc5 = st.columns(5)

            mc_values = dict(zip(monte_carlo_summary["Metric"], monte_carlo_summary["Value"]))

            mc1.metric("Expected Return", f"{mc_values['Expected Final Return']:.2%}")
            mc2.metric("Median Return", f"{mc_values['Median Final Return']:.2%}")
            mc3.metric("5th Percentile", f"{mc_values['5th Percentile']:.2%}")
            mc4.metric("95th Percentile", f"{mc_values['95th Percentile']:.2%}")
            mc5.metric("Probability of Loss", f"{mc_values['Probability of Loss']:.2%}")

            st.info(
                """
                **Monte Carlo interpretation:**  
                The 5th percentile is a downside scenario. It means only 5% of simulations ended below this return.  
                The 95th percentile is an upside scenario. It means 95% of simulations ended below this return and only 5% ended above it.

                The range between the 5th and 95th percentile gives a simulated uncertainty band for possible future returns.
                """
            )

            st.plotly_chart(
                plot_monte_carlo(monte_carlo_paths),
                width="stretch"
            )

            st.dataframe(monte_carlo_summary)

        with page4:
            st.subheader("Stock Price Evolution")

            price_chart = stock_prices.pivot(
                index="Date",
                columns="Ticker",
                values="Price"
            )

            st.plotly_chart(
                plot_line(price_chart, "Stock Price Evolution", "Price"),
                width="stretch"
            )

            st.subheader("Individual Stock Performance")
            st.plotly_chart(
                plot_line(individual_perf, "Individual Stock Performance", "Cumulative Return"),
                width="stretch"
            )

            st.subheader("Monthly Returns Table")
            st.dataframe(monthly_returns.style.format("{:.2%}"))

            st.subheader("Correlation Heatmap")
            st.plotly_chart(
                plot_correlation_heatmap(correlation),
                width="stretch"
            )

            st.subheader("Correlation Matrix")
            st.dataframe(correlation.style.format("{:.2f}"))

            st.subheader("Volatility Ranking")

            volatility_display = volatility_df.copy()
            volatility_display["Annual Volatility"] = volatility_display["Annual Volatility"].map("{:.2%}".format)

            st.dataframe(volatility_display)

        with page5:
            st.subheader("Executive Summary")

            summary_display = summary_df.copy()
            summary_display["Value"] = summary_display["Value"].astype(str)

            st.dataframe(summary_display)

            st.subheader("Model Interpretation")

            st.markdown(
                f"""
                **Top ranked stock:** {latest_scores.iloc[0]["Ticker"]}

                The model ranks stocks using:

                - 40% Composite Momentum Z-Score
                - 30% Sharpe Proxy Z-Score
                - 30% Relative Strength vs SPY Z-Score
                - SMA200 trend filter for position selection

                **Portfolio mode:** {portfolio_mode}  
                **Rebalance frequency:** {rebalance_frequency}  
                **Weighting method:** {weighting_method}  
                **Transaction cost:** {transaction_cost:.4%}

                This dashboard is a quantitative research tool, not an investment recommendation.
                """
            )

            excel_file = convert_to_excel(
                summary_df,
                current_holdings,
                professional_ranking,
                strategy_performance,
                benchmark_comparison,
                monthly_returns,
                rolling_metrics,
                correlation,
                individual_perf,
                volatility_df,
                final_data,
                monte_carlo_summary,
                turnover_df
            )

            st.download_button(
                label="Download Excel Report",
                data=excel_file,
                file_name="quant_dashboard_report.xlsx",
                mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
            )