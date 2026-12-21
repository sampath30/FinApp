import importlib.util
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

import streamlit as st

missing = [m for m in ("numpy", "pandas", "plotly", "yfinance") if importlib.util.find_spec(m) is None]
if missing:
    st.error(f"Missing packages: {', '.join(missing)}. Add requirements.txt to your GitHub "
             "repository (same folder as app.py, or the repository root), then reboot the app.")
    st.stop()

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from plotly.subplots import make_subplots

st.set_page_config(page_title="FINAPP", page_icon="📈", layout="wide")

# ---------- Visual theme ----------
st.markdown("""
<style>
:root { --finapp-green: #0f9d76; --finapp-dark: #102a43; --finapp-muted: #627d98; }
.stApp { background: linear-gradient(180deg, #f5f9fc 0%, #ffffff 34%, #f7fafc 100%); }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1500px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #102a43 0%, #163f5c 100%); }
[data-testid="stSidebar"] * { color: #f4f8fb !important; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding: 9px 13px; border-radius: 11px; }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) { background: rgba(88, 210, 164, .20); }
[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p { color: #8df0c5 !important; font-weight: 700; }
[data-testid="stMetric"] { background: #ffffff; border: 1px solid #e5edf3; padding: 15px 16px; border-radius: 14px; box-shadow: 0 4px 14px rgba(16,42,67,.045); }
[data-testid="stMetricLabel"] { color: #627d98; }
[data-testid="stMetricValue"] { color: #102a43; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; }
h1, h2, h3 { color: #102a43; letter-spacing: -0.025em; }
.stButton > button { border-radius: 10px; font-weight: 650; }
[data-testid="stDataFrame"] { border: 1px solid #e5edf3; border-radius: 12px; overflow: hidden; }
.finapp-hero { padding: 32px 34px; border-radius: 22px; color: white;
  background: radial-gradient(circle at 85% 15%, rgba(119,255,205,.28), transparent 28%),
              linear-gradient(120deg, #102a43 0%, #145b66 55%, #0f9d76 100%);
  box-shadow: 0 14px 34px rgba(16,42,67,.16); margin: 0 0 22px 0; }
.finapp-eyebrow { text-transform: uppercase; letter-spacing: .16em; font-size: .76rem; font-weight: 750; color: #a8f0d3; }
.finapp-hero h1 { color: white !important; font-size: clamp(2.3rem, 5vw, 3.6rem); margin: 8px 0 5px 0; line-height: 1.05; }
.finapp-hero p { color: #e6f4f2; font-size: 1.05rem; max-width: 760px; margin: 10px 0 0 0; }
.finapp-chip { display: inline-block; margin-top: 20px; margin-right: 8px; padding: 7px 12px; border: 1px solid rgba(255,255,255,.25); border-radius: 30px; color: #f4fffb; background: rgba(255,255,255,.10); font-size: .82rem; }
.finapp-section-note { color: #627d98; margin-top: -8px; margin-bottom: 14px; }
</style>
""", unsafe_allow_html=True)

BANKS = {"Bank of Baroda": "BANKBARODA.NS", "Union Bank": "UNIONBANK.NS",
         "Central Bank": "CENTRALBK.NS", "UCO Bank": "UCOBANK.NS"}
STOCKS = {**BANKS, "SBI": "SBIN.NS", "Sun Pharma": "SUNPHARMA.NS"}
NIFTY = "^NSEI"
UP, DOWN = "#0f9d76", "#d64550"


@st.cache_data(ttl=30, show_spinner=False)
def history(symbol, period, interval):
    try:
        return yf.Ticker(symbol).history(period=period, interval=interval).dropna(subset=["Close"])
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def profile(symbol):
    try:
        return yf.Ticker(symbol).info or {}
    except Exception:
        return {}


@st.cache_data(ttl=900, show_spinner=False)
def news(symbol):
    try:
        items = []
        for raw in (yf.Ticker(symbol).news or [])[:6]:
            c = raw.get("content") or raw
            link = (c.get("canonicalUrl") or {}).get("url") or c.get("link")
            if c.get("title") and link:
                items.append((c["title"], link))
        return items
    except Exception:
        return []


@st.cache_data(ttl=900, show_spinner=False)
def macro_news():
    url = ("https://news.google.com/rss/search?q="
           + quote_plus("India economy RBI inflation GDP when:7d") + "&hl=en-IN&gl=IN&ceid=IN:en")
    try:
        with urlopen(Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=10) as reply:
            root = ET.fromstring(reply.read())
        return [(i.findtext("title"), i.findtext("link"), (i.findtext("pubDate") or "")[:16])
                for i in root.findall("./channel/item")[:8]]
    except Exception:
        return []


def quote(symbol):
    d = history(symbol, "5d", "1d")
    if len(d) < 2:
        return None
    last, prev = d["Close"].iloc[-1], d["Close"].iloc[-2]
    return last, (last / prev - 1) * 100


def rsi(close, n=14):
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    loss = -delta.clip(upper=0).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + gain / loss)


def table(cols, rows):
    st.dataframe(pd.DataFrame(rows, columns=cols), hide_index=True)


def bars(title, labels, series):
    st.markdown(f"**{title}**")
    st.bar_chart(pd.DataFrame(series, index=labels), stack=False, horizontal=True)


# ---------- Sidebar ----------
st.sidebar.title("📈 FINAPP")
PAGES = ["🏠 Overview", "📈 Live market", "🔎 Stock analysis", "📝 Paper trading", "💼 Portfolio", "📚 Research results"]
page = st.sidebar.radio("Menu", PAGES, label_visibility="collapsed")
st.sidebar.divider()

# Keep one display name per NSE ticker so the same stock cannot appear twice.
_unique_stocks = {}
_seen_symbols = set()
for stock_name, stock_symbol in STOCKS.items():
    normalized_symbol = stock_symbol.strip().upper()
    if normalized_symbol not in _seen_symbols:
        _unique_stocks[stock_name] = normalized_symbol
        _seen_symbols.add(normalized_symbol)
STOCKS = _unique_stocks

name = st.sidebar.selectbox("Stock", list(STOCKS))
symbol = STOCKS[name]
refresh = st.sidebar.select_slider("Refresh every (seconds)", [30, 60, 120, 300], value=60)
rf = st.sidebar.number_input("Risk-free rate (% a year)", 0.0, 15.0, 6.5, 0.25) / 100
st.sidebar.caption("Prices come from Yahoo Finance and may be delayed. For education, not investment advice.")


# ---------- Live ticker and candlestick ----------
@st.fragment(run_every=refresh)
def live_market():
    st.title("Market Data")
    st.caption("Live market prices and technical charts for the selected stocks.")
    st.markdown("---")
    st.subheader("Stock Market Watchlist")

    for row in range(0, len(STOCKS), 4):
        cols = st.columns(4)
        for col, (label, sym) in zip(cols, list(STOCKS.items())[row:row + 4]):
            q = quote(sym)
            if q:
                col.metric(label, f"₹{q[0]:,.2f}", f"{q[1]:+.2f}%")
            else:
                col.metric(label, "No data")

    st.subheader(f"Technical Chart — {name}")
    windows = {"Today, 1 min": ("1d", "1m"), "5 days, 5 min": ("5d", "5m"),
               "1 month": ("1mo", "1d"), "1 year": ("1y", "1d"), "5 years": ("5y", "1wk")}
    choice = st.radio("Window", list(windows), index=1, horizontal=True)
    d = history(symbol, *windows[choice])
    if d.empty:
        st.info("No price data received. Check the symbol or wait for the next refresh.")
        return
    fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.62, 0.18, 0.2],
                        vertical_spacing=0.03)
    fig.add_trace(go.Candlestick(x=d.index, open=d.Open, high=d.High, low=d.Low, close=d.Close,
                                 name="Price", increasing_line_color=UP, decreasing_line_color=DOWN), 1, 1)
    for n in (20, 50):
        fig.add_trace(go.Scatter(x=d.index, y=d.Close.rolling(n).mean(), name=f"SMA {n}"), 1, 1)
    colors = np.where(d.Close >= d.Open, UP, DOWN)
    fig.add_trace(go.Bar(x=d.index, y=d.Volume, marker_color=colors, name="Volume"), 2, 1)
    fig.add_trace(go.Scatter(x=d.index, y=rsi(d.Close), name="RSI 14"), 3, 1)
    for level in (30, 70):
        fig.add_hline(y=level, line_dash="dot", line_color="gray", row=3, col=1)
    breaks = [dict(bounds=["sat", "mon"])]
    if windows[choice][1] in ("1m", "5m"):
        breaks.append(dict(bounds=[15.5, 9.25], pattern="hour"))
    if windows[choice][1] != "1wk":
        fig.update_xaxes(rangebreaks=breaks)
    fig.update_layout(height=680, xaxis_rangeslider_visible=False, margin=dict(l=0, r=0, t=10, b=0),
                      legend=dict(orientation="h"))
    st.plotly_chart(fig)
    st.caption(f"Latest candle: {d.index[-1]:%d %b %Y, %H:%M}")


@st.fragment(run_every=refresh)
def market_metrics():
    items = {"NIFTY 50": NIFTY, "Sensex": "^BSESN", "Bank Nifty": "^NSEBANK",
             "India VIX": "^INDIAVIX", "USD/INR": "INR=X", "Brent crude (USD)": "BZ=F",
             "Gold (USD)": "GC=F", "US 10-year yield (%)": "^TNX"}
    labels = list(items)
    for start in range(0, len(labels), 4):
        cols = st.columns(4)
        for col, label in zip(cols, labels[start:start + 4]):
            with col.container(border=True):
                q = quote(items[label])
                if q:
                    st.metric(label, f"{q[0]:,.2f}", f"{q[1]:+.2f}%")
                else:
                    st.metric(label, "No data")


if page == PAGES[0]:
    st.markdown("""
    <section class="finapp-hero">
      <div class="finapp-eyebrow">Markets • Analytics • Research</div>
      <h1>FINAPP</h1>
      <p>Your all-in-one financial markets workspace. Track Indian equities, explore market movements,
      analyse risk and fundamentals, test portfolio ideas and practise trading — all in one place.</p>
      <span class="finapp-chip">📈 Live market watch</span>
      <span class="finapp-chip">📊 Quantitative insights</span>
      <span class="finapp-chip">💼 Portfolio tools</span>
    </section>
    """, unsafe_allow_html=True)
    st.subheader("Market Overview")
    st.markdown('<div class="finapp-section-note">Key indices, volatility and global indicators at a glance.</div>', unsafe_allow_html=True)
    market_metrics()
    st.caption("Change is against the previous close. Prices may be delayed.")
    st.subheader("Market & Macroeconomic News")
    headlines = macro_news()
    for title, link, date in headlines:
        st.markdown(f"- [{title}]({link}) ({date})")
    if not headlines:
        st.info("News could not be loaded. Refresh the page in a few minutes.")


elif page == PAGES[1]:
    live_market()

elif page == PAGES[2]:
    st.title("Stock Analysis")
    st.caption(f"Quantitative performance, risk metrics and fundamentals for {name}.")
    d = history(symbol, "1y", "1d")
    if len(d) < 60:
        st.info("Not enough price history to analyse this stock.")
    else:
        close = d.Close
        ret = close.pct_change().dropna()
        total = (close.iloc[-1] / close.iloc[0] - 1) * 100
        vol = ret.std() * np.sqrt(252)
        sharpe = (ret.mean() * 252 - rf) / vol
        drawdown = (close / close.cummax() - 1).min() * 100
        var95 = -np.percentile(ret, 5) * 100
        index = history(NIFTY, "1y", "1d")
        beta = np.nan
        if not index.empty:
            pair = pd.concat([ret, index.Close.pct_change()], axis=1, join="inner").dropna()
            beta = pair.cov().iloc[0, 1] / pair.iloc[:, 1].var()
        sma20, sma50 = close.rolling(20).mean().iloc[-1], close.rolling(50).mean().iloc[-1]
        strength = rsi(close).iloc[-1]

        st.subheader("Performance & Risk Metrics")
        st.caption(f"{name} — one-year quantitative analysis")
        a, b, c = st.columns(3)
        a.metric("Return", f"{total:.1f}%")
        b.metric("Volatility", f"{vol * 100:.1f}%")
        c.metric("Sharpe ratio", f"{sharpe:.2f}")
        a.metric("Max drawdown", f"{drawdown:.1f}%")
        b.metric("1-day VaR (95%)", f"{var95:.2f}%")
        c.metric("Beta vs NIFTY 50", "n/a" if np.isnan(beta) else f"{beta:.2f}")

        st.subheader("Fundamental Data")
        info = profile(symbol)
        pct = lambda v: "n/a" if v is None else f"{v * 100:.1f}%"
        num = lambda v: "n/a" if v is None else f"{v:.2f}"
        table(["Fundamental", "Value"], [
            ["P/E", num(info.get("trailingPE"))], ["P/B", num(info.get("priceToBook"))],
            ["Return on equity", pct(info.get("returnOnEquity"))],
            ["Return on assets", pct(info.get("returnOnAssets"))],
            ["Market cap (₹ crore)", f"{info['marketCap'] / 1e7:,.0f}" if info.get("marketCap") else "n/a"]])

        st.subheader("Qualitative Insights")
        st.caption("Written by fixed rules from the numbers above, not by an analyst.")
        st.markdown(f"""
- **Trend:** the 20-day average is {'above' if sma20 > sma50 else 'below'} the 50-day average, a {'positive' if sma20 > sma50 else 'weak'} signal.
- **Momentum:** RSI is {strength:.0f}, which is {'overbought' if strength > 70 else 'oversold' if strength < 30 else 'neutral'}.
- **Risk:** volatility is {'high' if vol > 0.35 else 'moderate' if vol > 0.2 else 'low'} and the worst fall from a peak was {abs(drawdown):.0f}%.
- **Reward for risk:** returns {'beat' if sharpe > 0 else 'did not beat'} the risk-free rate over the year.
""")
        if info.get("longBusinessSummary"):
            with st.expander("About the business"):
                st.write(info["longBusinessSummary"])
        st.subheader("Recent Stock News")
        headlines = news(symbol)
        for title, link in headlines:
            st.markdown(f"- [{title}]({link})")
        if not headlines:
            st.write("No headlines available right now.")

elif page == PAGES[3]:
    st.title("Paper Trading")
    st.caption("Practise buying and selling shares with virtual money. No real orders are placed.")
    st.subheader("Order Entry")
    st.session_state.setdefault("cash", 1_000_000.0)
    st.session_state.setdefault("holdings", {})
    q = quote(symbol)
    if q:
        price = float(q[0])
        qty = st.number_input(f"Quantity of {name} at about ₹{price:,.2f}", 1, 100000, 10)
        buy, sell = st.columns(2)
        held, cost = st.session_state.holdings.get(symbol, (0, 0.0))
        if buy.button("Buy", type="primary"):
            if qty * price > st.session_state.cash:
                st.error("Not enough cash. Reduce the quantity.")
            else:
                st.session_state.cash -= qty * price
                st.session_state.holdings[symbol] = (held + qty, cost + qty * price)
                st.success(f"Bought {qty} shares of {name}.")
        if sell.button("Sell"):
            if qty > held:
                st.error(f"You hold only {held} shares.")
            else:
                st.session_state.cash += qty * price
                st.session_state.holdings[symbol] = (held - qty, cost * (held - qty) / held)
                st.success(f"Sold {qty} shares of {name}.")
    else:
        st.info("Trading is unavailable until a price loads.")
    st.subheader("Portfolio Holdings")
    rows = []
    for sym, (n, cost) in st.session_state.holdings.items():
        now = quote(sym)
        if n and now:
            rows.append([sym, n, round(cost / n, 2), round(now[0], 2), round(n * now[0] - cost, 2)])
    st.metric("Cash available", f"₹{st.session_state.cash:,.0f}")
    table(["Symbol", "Shares", "Average price", "Last price", "Profit or loss"], rows)
    st.caption("Holdings reset when the browser session ends. No real orders are placed.")

elif page == PAGES[4]:
    st.title("Portfolio Optimisation")
    st.caption("Compare portfolio allocations using historical returns, volatility and risk-adjusted performance.")
    st.subheader("Portfolio Inputs")
    picks = st.multiselect("Stocks", list(STOCKS), default=list(STOCKS)[:5])
    years = st.radio("History", ["1y", "5y"], index=1, horizontal=True)
    series = {p: history(STOCKS[p], years, "1d") for p in picks}
    series = {p: x.Close for p, x in series.items() if not x.empty}
    returns = pd.DataFrame(series).pct_change(fill_method=None).dropna()
    if len(series) < 2 or len(returns) < 60:
        st.info("Choose at least two stocks with enough shared history.")
    else:
        mu, cov = returns.mean().values * 252, returns.cov().values * 252
        w = np.random.default_rng(42).dirichlet(np.ones(len(series)), 5000)
        r = w @ mu
        v = np.sqrt(np.einsum("ij,jk,ik->i", w, cov, w))
        s = (r - rf) / v
        best, safest = s.argmax(), v.argmin()
        st.subheader("Optimal Asset Allocation")
        table(["Stock", "Max Sharpe weight %", "Min volatility weight %"],
              [[p, round(w[best, i] * 100, 1), round(w[safest, i] * 100, 1)] for i, p in enumerate(series)])
        st.subheader("Efficient Frontier")
        fig = go.Figure(go.Scatter(x=v * 100, y=r * 100, mode="markers", name="Portfolios",
                                   marker=dict(color=s, colorscale="Viridis", showscale=True, size=4)))
        fig.add_trace(go.Scatter(x=[v[best] * 100], y=[r[best] * 100], mode="markers", name="Max Sharpe",
                                 marker=dict(symbol="star", size=18, color=DOWN)))
        fig.update_layout(xaxis_title="Volatility %", yaxis_title="Annual return %",
                          legend=dict(orientation="h"))
        st.plotly_chart(fig)
        st.caption("Weights are chosen on past data, so this is not a forecast.")

elif page == PAGES[5]:
    st.title("Research Results")
    st.caption("Fixed results from your reports. These do not update with live prices.")
    st.subheader("Bank Performance Prediction Models")
    with st.expander("Bank ML models", expanded=True):
        st.write("40 bank-years, leave-one-out cross-validation, Benjamini-Hochberg correction "
                 "(0 significant indicators).")
        models = ["Logistic regression", "Decision tree", "Random forest"]
        table(["Model", "Accuracy %", "Balanced accuracy %", "F1", "ROC-AUC"],
              [[models[0], 60.0, 60.1, 0.619, 0.649], [models[1], 77.5, 78.0, 0.780, 0.715],
               [models[2], 65.0, 64.1, 0.696, 0.669]])
        bars("Model comparison", models, {"Accuracy": [0.600, 0.775, 0.650], "ROC-AUC": [0.649, 0.715, 0.669]})
        bars("Random forest importance", ["ROA", "ROE", "NNPA", "GNPA", "Net profit"],
             {"Importance": [0.109, 0.107, 0.104, 0.102, 0.095]})
        st.warning("Small sample: exploratory only. ROA and ROE show the strongest unadjusted links.")
    st.subheader("Portfolio Optimisation & Trading Strategy")
    with st.expander("Portfolio, ARDL and trading rules"):
        st.write("5-year max-Sharpe mix: Bank of Baroda 46.3%, Union Bank 53.7% (Sharpe 0.82). "
                 "Methods: Markowitz, ADF, ARDL bounds test, SMA 5/20, ARDL forecast rule.")
        table(["Measure", "1 year", "5 years"],
              [["Bounds test F", "1.89 (no link)", "2.88 (inconclusive)"],
               ["Test window: buy-and-hold", "27.0%", "35.0%"],
               ["Test window: ARDL rule", "10.1%", "16.3%"],
               ["Full sample: SMA 5/20", "-0.2%", "79.7%"]])
        bars("Price change by bank", list(BANKS),
             {"1 year %": [6.4, 39.1, -8.1, -18.5], "5 years %": [340.2, 484.7, 63.7, 90.9]})
        st.warning("No trading rule beat buy-and-hold on return. The 1-year optimum (100% Union) is unstable.")
    st.subheader("Five-Stock Portfolio Analysis")
    with st.expander("Five-stock portfolio"):
        cols = ["Portfolio", "Return %", "Volatility %", "Sharpe"]
        saved = {"5 years": [["Equal weight", 9.1, 15.2, 0.22], ["Min variance", 11.5, 14.1, 0.41],
                             ["Max Sharpe", 21.7, 16.7, 0.95], ["Risk parity", 9.9, 14.6, 0.28],
                             ["NIFTY 50", 8.9, 13.8, 0.23]],
                 "1 year": [["Equal weight", 1.1, 17.5, -0.24], ["Min variance", 9.6, 15.8, 0.27],
                            ["Max Sharpe", 21.5, 18.3, 0.89], ["Risk parity", 3.6, 16.6, -0.10],
                            ["NIFTY 50", -0.3, 14.9, -0.38]]}
        for window, rows in saved.items():
            st.markdown(f"**{window}**")
            table(cols, rows)
        st.info("Sun Pharma and SBI gave the best return for risk. "
                "Methods also included VaR, drawdown, efficient frontier, ADF, ARDL and diagnostics.")
