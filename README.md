# Quant Edge Program

## File

```text
QuantEdgeProgram.py
```

---

# Overview

Quant Edge Program is a quantitative investing and portfolio analytics platform built using Python, Streamlit and Yahoo Finance data.

The objective of the project is not to predict stock prices.

The objective is to identify situations where the probability of future outperformance may be higher than average.

This concept is known as:

```text
Edge
```

The entire project revolves around finding, measuring and exploiting an investment edge.

---

# What is an Edge?

In investing, an edge is a statistical advantage.

It is not certainty.

It is not prediction.

It is not knowing what a stock will do tomorrow.

Instead, an edge is a measurable characteristic that increases the probability of success over many investment decisions.

Example:

Imagine two investors.

Investor A selects stocks randomly.

Investor B uses a process that historically increases the probability of selecting stronger stocks.

If Investor A has:

```text
50% success rate
```

and Investor B has:

```text
58% success rate
```

then Investor B possesses an edge.

A difference of only a few percentage points may seem small.

However, over hundreds or thousands of decisions, it can create enormous differences in wealth creation.

This is how most professional investors think.

---

# What an Edge is NOT

An edge does not mean:

```text
Predicting tomorrow's price
Predicting next week's return
Knowing the future
Being right all the time
```

Even the best investors lose money frequently.

The goal is not to be right every time.

The goal is:

```text
Make better decisions than average.
```

over a very large number of observations.

---

# How Professional Investors Create an Edge

Different investors use different sources of edge.

---

## Warren Buffett

Primary Edge:

```text
Business Quality
Valuation
Competitive Advantage
Management Quality
```

---

## Peter Lynch

Primary Edge:

```text
Company Research
Growth Identification
Fundamental Analysis
```

---

## Renaissance Technologies

Primary Edge:

```text
Statistics
Patterns
Machine Learning
Massive Data Analysis
```

---

## Trend Following Funds

Primary Edge:

```text
Momentum
Trend Persistence
Risk Management
```

---

## Quantitative Hedge Funds

Primary Edge:

```text
Factor Investing
Momentum
Relative Strength
Volatility Analysis
Portfolio Optimization
```

---

# The Edge Used in this Project

This project attempts to create a:

```text
Momentum + Relative Strength + Trend Edge
```

The model assumes that stocks with:

```text
Strong Momentum
Strong Relative Strength
Strong Trends
Controlled Volatility
Small Drawdowns
```

have a higher probability of future outperformance than stocks without those characteristics.

This idea is supported by decades of academic research in:

- Factor Investing
- Momentum Investing
- Trend Following
- Quantitative Portfolio Management

---

# Quantitative Philosophy

The project follows a simple philosophy:

```text
Strong Stocks Tend To Stay Strong Longer Than Most Investors Expect.
```

and

```text
Weak Stocks Tend To Stay Weak Longer Than Most Investors Expect.
```

The model attempts to identify the strongest stocks in a predefined universe.

---

# Project Architecture

```text
QuantEdgeProgram.py

│
├── Data Collection
├── Signal Generation
├── Ranking Engine
├── Portfolio Construction
├── Backtesting
├── Risk Analytics
├── Monte Carlo Simulation
├── Benchmark Analysis
└── Excel Reporting
```

---

# Investment Process

The strategy follows a structured process.

```text
Download Market Data
        ↓
Create Signals
        ↓
Calculate Edge Score
        ↓
Rank Stocks
        ↓
Select Portfolio
        ↓
Allocate Weights
        ↓
Calculate Returns
        ↓
Evaluate Risk
        ↓
Generate Reports
```

---

# Data Source

The project uses:

```python
yfinance
```

Data includes:

- Historical Prices
- Daily Returns
- Benchmark Data

Benchmarks:

```text
SPY
QQQ
```

---

# Signals Used

The model currently uses:

## Momentum Signals

```text
Momentum 1M
Momentum 3M
Momentum 6M
Momentum 12M
Composite Momentum
```

---

## Relative Strength

```text
Stock Return - SPY Return
```

Measures market outperformance.

---

## Volatility Signals

```text
Volatility 20D
Volatility 60D
Volatility Ratio
```

Measure risk.

---

## Trend Signals

```text
SMA50
SMA100
SMA200
Trend Strength
Trend Alignment
```

Measure trend quality.

---

## Drawdown Signals

```text
Drawdown From High
Breakout 252D
```

Measure proximity to highs.

---

# Edge Score

The Edge Score is the heart of the project.

Every stock receives a score.

Higher scores indicate stronger quantitative characteristics.

Current weights:

```text
30% Composite Momentum
25% Relative Strength
20% Sharpe Proxy
10% Trend Strength
5% Trend Alignment
5% Drawdown Quality
5% Volatility Ratio Quality
```

Stocks are ranked according to this score.

---

# Portfolio Construction

The system supports:

## Automatic Portfolio Selection

The model selects the highest ranked stocks.

Example:

```text
Portfolio Size = 5
```

Top 5 ranked stocks are selected.

---

## Manual Portfolio Selection

The user chooses the portfolio constituents.

The system still calculates:

- Returns
- Risk
- Drawdowns
- Monte Carlo Results

for the selected assets.

---

# Weighting Methods

## Equal Weight

Example:

```text
5 Stocks
20% Each
```

---

## Edge Score Weight

Higher ranked stocks receive larger allocations.

---

# Risk Management

The system includes:

## Trend Filter

```text
Price > SMA200
```

Purpose:

Avoid weak long-term trends.

---

## Transaction Costs

Simulates realistic trading friction.

---

## Turnover Analysis

Measures portfolio changes through time.

---

# Performance Evaluation

The dashboard calculates:

## Performance Metrics

```text
Annual Return
CAGR
Total Return
```

---

## Risk Metrics

```text
Volatility
Sharpe Ratio
Sortino Ratio
Calmar Ratio
Max Drawdown
```

---

## Benchmark Metrics

```text
SPY Comparison
QQQ Comparison
Alpha Analysis
```

---

# Monte Carlo Simulation

The project simulates thousands of future return paths.

Outputs:

```text
Expected Return
Median Return
5th Percentile
95th Percentile
Probability of Loss
```

Purpose:

Estimate uncertainty.

---

# What the 5th Percentile Means

Example:

```text
5th Percentile = -18%
```

Interpretation:

Only 5% of simulations produced a return worse than -18%.

This can be viewed as a downside stress scenario.

---

# What the 95th Percentile Means

Example:

```text
95th Percentile = +42%
```

Interpretation:

Only 5% of simulations produced a return better than +42%.

This represents a strong upside scenario.

---

# Current Strengths

The project currently includes:

✅ Multi-Factor Ranking

✅ Momentum Analysis

✅ Relative Strength Analysis

✅ Trend Following

✅ Risk Metrics

✅ Monte Carlo Simulation

✅ Portfolio Construction

✅ Benchmark Comparison

✅ Excel Reporting

✅ Interactive Dashboard

---

# Current Limitations

The model does NOT currently use:

```text
Fundamental Analysis
Valuation Metrics
Earnings Growth
Macroeconomic Data
News Sentiment
Alternative Data
Machine Learning
```

Therefore:

The model is currently:

```text
100% Price-Based
```

---

# High Impact Improvements

If this project is revisited in the future, these improvements would likely have the largest impact.

---

## 1. Add Fundamental Factors

Examples:

```text
ROE
ROIC
Revenue Growth
EPS Growth
Free Cash Flow Growth
Debt Ratios
```

Expected Impact:

```text
Very High
```

---

## 2. Add Sector Constraints

Current issue:

```text
Too many technology stocks may be selected.
```

Improvement:

```text
Maximum holdings per sector.
```

Expected Impact:

```text
High
```

---

## 3. Add Volatility-Based Position Sizing

Current:

```text
Equal Weight
```

Future:

```text
Inverse Volatility Weighting
Risk Parity
```

Expected Impact:

```text
Very High
```

---

## 4. Add Market Regime Detection

Examples:

```text
Bull Market
Bear Market
Sideways Market
```

Expected Impact:

```text
Very High
```

---

## 5. Add Portfolio Optimization

Examples:

```text
Mean Variance Optimization
Maximum Sharpe Portfolio
Risk Parity
Black-Litterman
```

Expected Impact:

```text
Extremely High
```

---

## 6. Add Fundamental Data APIs

Examples:

```text
FinancialModelingPrep
AlphaVantage
Polygon
```

Expected Impact:

```text
Extremely High
```

---

## 7. Add Machine Learning

Only after:

- Fundamentals
- Portfolio Optimization
- Risk Models

are implemented.

Expected Impact:

```text
Potentially High
```

but only if implemented correctly.

---

# Realistic Assessment

Current Version

```text
Python Level:
Intermediate to Advanced

Finance Level:
Intermediate

Quantitative Investing Level:
Intermediate
```

Compared with typical GitHub projects:

```text
Above Average
```

Compared with professional hedge funds:

```text
Research Prototype
```

which is exactly how most professional systems begin.

---

# Final Thought

The purpose of this project is not to find certainty.

The purpose is to create a systematic process for making better investment decisions.

The goal is not:

```text
Predict the future.
```

The goal is:

```text
Increase the probability of success.
```

That is the essence of finding an edge.

Over time, consistent small edges can compound into significant investment results.