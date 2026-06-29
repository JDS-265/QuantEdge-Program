# Quant Edge Program — User Guide

## Overview

Quant Edge Program is a Python-based quantitative investing and portfolio analytics platform built with Streamlit.

The dashboard uses Yahoo Finance market data and applies a multi-factor ranking model to identify stocks with strong quantitative characteristics.

This project covers:

- Quantitative stock ranking
- Momentum investing
- Relative strength analysis
- Trend following
- Portfolio construction
- Portfolio rebalancing
- Risk analysis
- Benchmark comparison
- Monte Carlo simulation
- Excel reporting

---

# What is an Edge?

In investing, an edge is a statistical advantage.

The objective of this dashboard is not to predict future prices with certainty.

The objective is to identify stocks that exhibit characteristics historically associated with stronger future performance.

This project focuses on:

- Momentum
- Relative Strength
- Trend Following
- Risk-Adjusted Performance

---

# Main Features

## Data Source

```python
import yfinance as yf
```

The dashboard automatically retrieves:

- Historical prices
- Daily returns
- Benchmark data

---

# Investment Universe

The user can define the universe of stocks to analyse.

Examples:

- AAPL
- MSFT
- NVDA
- TSLA
- CRWD
- AMD
- AVGO
- UNH

The model only ranks and selects stocks within the chosen universe.

---

# Portfolio Selection

## Automatic Model Selection

The model automatically selects the highest-ranked stocks.

Example:

```text
Portfolio Size = 5
```

The ranking engine attempts to select the top 5 stocks.

If the Trend Filter is active, fewer stocks may be selected if some candidates fail the filter.

## Manual Portfolio Selection

The user manually chooses portfolio constituents.

The dashboard still calculates:

- Returns
- Risk metrics
- Drawdowns
- Monte Carlo simulations
- Benchmark comparisons

---

# Edge Score

The Edge Score is the core ranking metric of the model.

Current factor weights:

```text
30% Composite Momentum
25% Relative Strength
20% Sharpe Proxy
10% Trend Strength
5% Trend Alignment
5% Drawdown Quality
5% Volatility Ratio Quality
```

Higher Edge Scores receive higher rankings.

## Why the Edge Score Exists

The purpose of the Edge Score is to identify stocks that exhibit multiple desirable characteristics simultaneously.

The model assumes that stocks with:

- Strong Momentum
- Strong Relative Strength
- Strong Trends
- Controlled Volatility
- Small Drawdowns

have a higher probability of future outperformance than stocks lacking those characteristics.

The Edge Score is a ranking tool, not a prediction tool.

---

# Quantitative Factors

## Momentum Signals

- Momentum 1M
- Momentum 3M
- Momentum 6M
- Momentum 12M
- Composite Momentum

## Relative Strength

```text
Stock 12M Return - SPY 12M Return
```

Positive values indicate outperformance versus the market.

## Trend Signals

- SMA50
- SMA100
- SMA200
- Trend Strength
- Trend Alignment

Trend Alignment:

```text
Price > SMA50 > SMA100 > SMA200
```

## Volatility Signals

- Volatility 20D
- Volatility 60D
- Volatility Ratio

## Drawdown Signals

- Drawdown From High
- Breakout 252D

---

# Trend Filter

Formula:

```text
Price > SMA200
```

Purpose:

Reduce exposure to weak market trends.

---

# Rebalancing

Supported frequencies:

## Daily

Highest turnover.

## Monthly

Recommended for most investors.

## Quarterly

Lowest turnover.

---

# Portfolio Weighting

## Equal Weight

Example:

```text
5 Stocks = 20% Each
```

## Edge Score Weight

Higher-ranked stocks receive larger allocations.

---

# Transaction Costs

The dashboard includes transaction costs.

Purpose:

Create a more realistic backtest.

Example:

```text
0.10%
```

---

# Benchmarks

## SPY

S&P 500 benchmark.

## QQQ

Nasdaq-100 benchmark.

---

# Performance Metrics

- Annual Return
- CAGR
- Annual Volatility
- Sharpe Ratio
- Sortino Ratio
- Calmar Ratio
- Max Drawdown

---

# Alpha Analysis

The dashboard compares performance against:

- SPY
- QQQ

Formula:

```text
Alpha = Strategy CAGR - Benchmark CAGR
```

Positive alpha indicates outperformance.

---

# Turnover Analysis

The dashboard tracks:

- Average Daily Turnover
- Stocks Added
- Stocks Removed
- Trading Costs

High turnover usually means:

- More trades
- Higher costs
- Higher execution risk

---

# Monte Carlo Simulation

Default:

```text
5000 Simulations
1 Year Horizon
```

Outputs:

- Expected Return
- Median Return
- 5th Percentile
- 95th Percentile
- Probability of Loss

## Interpretation

Monte Carlo simulation does not predict the future.

It estimates a range of possible outcomes based on historical behaviour.

5th Percentile:

Only 5% of simulations finished below this value.

95th Percentile:

Only 5% of simulations finished above this value.

---

# Correlation Analysis

```text
+1.00 = Perfect positive correlation
 0.00 = No relationship
-1.00 = Perfect negative correlation
```

Lower correlations generally improve diversification.

---

# Excel Export

The dashboard exports a professional Excel report containing:

- Executive Summary
- Current Holdings
- Professional Ranking
- Strategy Performance
- Benchmark Comparison
- Monthly Returns
- Rolling Metrics
- Monte Carlo Results
- Turnover Analysis
- Correlation Matrix
- Volatility Ranking
- Model Data

---

# Technology Stack

```python
pandas
numpy
yfinance
plotly
streamlit
openpyxl
```

---

# Future Improvements

Potential future enhancements:

## Fundamental Factors

- ROE
- ROIC
- Revenue Growth
- EPS Growth
- Free Cash Flow Growth

## Portfolio Optimization

- Risk Parity
- Maximum Sharpe Portfolio
- Black-Litterman

## Market Regime Detection

- Bull Markets
- Bear Markets
- Sideways Markets

## Sector Constraints

Limit concentration risk by sector.

## Machine Learning

After fundamentals, risk models and portfolio optimization are implemented.

---

# Disclaimer

This dashboard is an educational and research tool.

It is not investment advice.

Past performance does not guarantee future results.

Investment decisions should be supported by additional research, risk analysis and professional judgement.
