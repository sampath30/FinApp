import importlib.util
import xml.etree.ElementTree as ET
from urllib.parse import quote_plus
from urllib.request import Request, urlopen

import streamlit as st

missing = [m for m in ("numpy", "pandas", "plotly", "yfinance", "arch") if importlib.util.find_spec(m) is None]
if missing:
    st.error(f"Missing packages: {', '.join(missing)}. Add requirements.txt to your GitHub "
             "repository (same folder as app.py, or the repository root), then reboot the app.")
    st.stop()

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import yfinance as yf
from arch import arch_model
from plotly.subplots import make_subplots

st.set_page_config(page_title="BankEdge | Trading & Portfolio Analytics", page_icon="📈", layout="wide")

# ---------- Visual theme ----------
st.markdown("""
<style>
:root { --bankedge-green: #0f9d76; --bankedge-dark: #102a43; --bankedge-muted: #627d98; }
.stApp { background: linear-gradient(180deg, #f5f9fc 0%, #ffffff 34%, #f7fafc 100%); }
.block-container { padding-top: 2rem; padding-bottom: 3rem; max-width: 1500px; }
[data-testid="stSidebar"] { background: linear-gradient(180deg, #102a43 0%, #163f5c 100%); }
[data-testid="stSidebar"] * { color: #f4f8fb; }
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-testid="stNumberInput"] input {
  background: #ffffff !important; border: 1px solid #d8e3eb !important;
  border-radius: 10px !important;
}
[data-testid="stSidebar"] [data-baseweb="select"],
[data-testid="stSidebar"] [data-baseweb="select"] *,
[data-testid="stSidebar"] [data-testid="stSelectbox"] *,
[data-testid="stSidebar"] [data-baseweb="input"],
[data-testid="stSidebar"] [data-baseweb="input"] *,
[data-testid="stSidebar"] [data-testid="stNumberInput"] *,
[data-testid="stSidebar"] input {
  color: #102a43 !important;
  -webkit-text-fill-color: #102a43 !important;
  opacity: 1 !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] svg,
[data-testid="stSidebar"] [data-testid="stSelectbox"] svg {
  fill: #102a43 !important;
  color: #102a43 !important;
}
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] [data-testid="stSelectbox"] [data-baseweb="select"] > div {
  background: #ffffff !important;
  min-height: 44px !important;
}
[data-testid="stSidebar"] [data-testid="stNumberInput"] button svg { fill: #102a43 !important; }
/* Keep sidebar field labels white while input values remain dark and readable. */
[data-testid="stSidebar"] [data-testid="stSelectbox"] > label,
[data-testid="stSidebar"] [data-testid="stSelectbox"] > label p,
[data-testid="stSidebar"] [data-testid="stSelectbox"] > label span,
[data-testid="stSidebar"] [data-testid="stNumberInput"] > label,
[data-testid="stSidebar"] [data-testid="stNumberInput"] > label p,
[data-testid="stSidebar"] [data-testid="stNumberInput"] > label span,
[data-testid="stSidebar"] .stSelectbox label,
[data-testid="stSidebar"] .stSelectbox label p,
[data-testid="stSidebar"] .stNumberInput label,
[data-testid="stSidebar"] .stNumberInput label p {
  color: #ffffff !important;
  -webkit-text-fill-color: #ffffff !important;
  opacity: 1 !important;
}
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
.bankedge-hero { padding: 32px 34px; border-radius: 22px; color: white;
  background: radial-gradient(circle at 85% 15%, rgba(119,255,205,.28), transparent 28%),
              linear-gradient(120deg, #102a43 0%, #145b66 55%, #0f9d76 100%);
  box-shadow: 0 14px 34px rgba(16,42,67,.16); margin: 0 0 22px 0; }
.bankedge-eyebrow { text-transform: uppercase; letter-spacing: .16em; font-size: .76rem; font-weight: 750; color: #a8f0d3; }
.bankedge-hero h1 { color: white !important; font-size: clamp(2.3rem, 5vw, 3.6rem); margin: 8px 0 5px 0; line-height: 1.05; }
.bankedge-hero p { color: #e6f4f2; font-size: 1.05rem; max-width: 760px; margin: 10px 0 0 0; }
.bankedge-chip { display: inline-block; margin-top: 20px; margin-right: 8px; padding: 7px 12px; border: 1px solid rgba(255,255,255,.25); border-radius: 30px; color: #f4fffb; background: rgba(255,255,255,.10); font-size: .82rem; }
.bankedge-section-note { color: #627d98; margin-top: -8px; margin-bottom: 14px; }
[data-testid="stPlotlyChart"], [data-testid="stDataFrame"] { border-radius: 14px; }
[data-testid="stTabs"] button { font-weight: 650; }
.stSelectbox [data-baseweb="select"] > div, .stMultiSelect [data-baseweb="select"] > div {
  border-radius: 10px; border-color: #d8e3eb;
}
hr { border-color: #dce6ed; }
</style>
""", unsafe_allow_html=True)

BANKS = {
    "Bank of Baroda": "BANKBARODA.NS",
    "Union Bank": "UNIONBANK.NS",
    "Central Bank": "CENTRALBK.NS",
    "UCO Bank": "UCOBANK.NS",
    "SBI": "SBIN.NS",
    "HDFC Bank": "HDFCBANK.NS",
}
# BankEdge focuses on the six-bank universe; non-bank stocks are excluded.
STOCKS = dict(BANKS)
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


def bank_metrics(symbol, risk_free_rate):
    """Return a comparable one-year snapshot for a bank; None if history is insufficient."""
    d = history(symbol, "1y", "1d")
    if d.empty or "Close" not in d:
        return None
    close = d["Close"].dropna()
    if len(close) < 2:
        return None

    returns = close.pct_change().dropna()
    if returns.empty:
        return None

    annual_vol = returns.std() * np.sqrt(252)
    annual_return = (close.iloc[-1] / close.iloc[0] - 1) * 100
    sharpe = np.nan
    if np.isfinite(annual_vol) and annual_vol > 0:
        sharpe = (returns.mean() * 252 - risk_free_rate) / annual_vol

    max_drawdown = (close / close.cummax() - 1).min() * 100
    var_95 = -np.percentile(returns, 5) * 100
    benchmark = history(NIFTY, "1y", "1d")
    beta = np.nan
    if not benchmark.empty and "Close" in benchmark:
        pair = pd.concat(
            [returns.rename("stock"), benchmark["Close"].pct_change().rename("market")],
            axis=1, join="inner"
        ).dropna()
        if len(pair) > 2 and pair["market"].var() > 0:
            beta = pair["stock"].cov(pair["market"]) / pair["market"].var()

    momentum = rsi(close).iloc[-1]
    sma20 = close.rolling(20).mean().iloc[-1]
    sma50 = close.rolling(50).mean().iloc[-1]
    previous_close = close.iloc[-2]
    latest_close = close.iloc[-1]
    day_change = ((latest_close / previous_close) - 1) * 100 if previous_close else np.nan

    return {
        "price": float(latest_close), "day_change": float(day_change),
        "return": float(annual_return), "volatility": float(annual_vol * 100),
        "sharpe": float(sharpe) if np.isfinite(sharpe) else np.nan,
        "drawdown": float(max_drawdown), "var95": float(var_95),
        "beta": float(beta) if np.isfinite(beta) else np.nan,
        "rsi": float(momentum) if np.isfinite(momentum) else np.nan,
        "trend": "Positive" if pd.notna(sma20) and pd.notna(sma50) and sma20 > sma50 else "Weak",
        "date": close.index[-1],
    }


def bank_snapshot(risk_free_rate):
    """Build one row per bank in the sidebar dropdown, retaining unavailable rows."""
    snapshots = []
    for bank_name, bank_symbol in BANKS.items():
        metrics = bank_metrics(bank_symbol, risk_free_rate)
        if metrics is None:
            snapshots.append({"Bank": bank_name, "NSE Symbol": bank_symbol, "metrics": None})
        else:
            snapshots.append({"Bank": bank_name, "NSE Symbol": bank_symbol, "metrics": metrics})
    return snapshots


def table(cols, rows):
    st.dataframe(pd.DataFrame(rows, columns=cols), hide_index=True, use_container_width=True)


def bars(title, labels, series):
    st.markdown(f"**{title}**")
    st.bar_chart(pd.DataFrame(series, index=labels), stack=False, horizontal=True)


# ---------- Sidebar ----------
st.sidebar.title("📈 BankEdge")
PAGES = ["🏠 Overview", "📈 Live market", "🔎 Stock analysis", "📝 Paper trading", "💼 Portfolio Optimization", "📚 Research results", "ℹ️ About"]
page = st.sidebar.radio("Menu", PAGES, label_visibility="collapsed")
st.sidebar.divider()

# Six unique bank tickers are shared consistently across all app tabs.
name = st.sidebar.selectbox(
    "Select bank stock", list(STOCKS.keys()), key="selected_bank",
    help="All six banks are displayed in the Live Market and Stock Analysis comparison tables."
)
symbol = STOCKS[name]
refresh = st.sidebar.select_slider("Refresh every (seconds)", [30, 60, 120, 300], value=60)
rf_percent = st.sidebar.number_input(
    "Risk-free rate (% a year)", min_value=0.0, max_value=15.0,
    value=6.5, step=0.25, format="%.2f", key="risk_free_rate"
)
rf = rf_percent / 100
st.sidebar.caption("Prices come from Yahoo Finance and may be delayed. For education, not investment advice.")


# ---------- Live ticker and candlestick ----------
@st.fragment(run_every=refresh)
def live_market():
    st.title("Market Data")
    st.caption("BankEdge | Live markets, bank-stock intelligence and portfolio analytics.")
    st.markdown("---")

    st.subheader("All Bank Stocks — Market Watchlist")
    snapshots = bank_snapshot(rf)
    # Render every bank in the dropdown; use two rows of three cards for six banks.
    for start in range(0, len(snapshots), 3):
        card_cols = st.columns(3)
        for col, item in zip(card_cols, snapshots[start:start + 3]):
            with col.container(border=True):
                metric = item["metrics"]
                st.caption(item["Bank"])
                if metric is None:
                    st.metric("Last price", "No data")
                    st.caption(item["NSE Symbol"])
                else:
                    st.metric("Last price", f"₹{metric['price']:,.2f}", f"{metric['day_change']:+.2f}%")
                    st.caption(item["NSE Symbol"])

    st.subheader("Bank-wise Market Data & Risk Indicators")
    st.caption("The table includes every bank in the Select bank stock dropdown. Metrics use the latest available one-year daily history.")
    rows = []
    for item in snapshots:
        m = item["metrics"]
        if m is None:
            rows.append([item["Bank"], item["NSE Symbol"], "No data", "No data", "—", "—", "—", "—", "—", "—", "—"])
        else:
            rows.append([
                item["Bank"], item["NSE Symbol"], f"₹{m['price']:,.2f}",
                f"{m['day_change']:+.2f}%", f"{m['return']:.2f}%",
                f"{m['volatility']:.2f}%",
                "n/a" if not np.isfinite(m["sharpe"]) else f"{m['sharpe']:.2f}",
                f"{m['drawdown']:.2f}%", f"{m['var95']:.2f}%",
                "n/a" if not np.isfinite(m["beta"]) else f"{m['beta']:.2f}",
                "n/a" if not np.isfinite(m["rsi"]) else f"{m['rsi']:.1f}",
            ])
    table(["Bank", "NSE Symbol", "Last Price", "Day Change", "1Y Return", "Volatility", "Sharpe", "Max Drawdown", "1D VaR 95%", "Beta", "RSI"], rows)

    st.markdown("---")
    st.subheader(f"Technical Chart — {name}")
    windows = {"Today, 1 min": ("1d", "1m"), "5 days, 5 min": ("5d", "5m"),
               "1 month": ("1mo", "1d"), "1 year": ("1y", "1d"), "5 years": ("5y", "1wk")}
    choice = st.radio("Chart window", list(windows), index=1, horizontal=True)
    d = history(symbol, *windows[choice])
    if d.empty:
        st.info(f"No chart data is currently available for {name} ({symbol}). The bank remains listed above; try another chart window or refresh later.")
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
    fig.update_layout(height=680, xaxis_rangeslider_visible=False,
                      margin=dict(l=0, r=0, t=10, b=0), legend=dict(orientation="h"),
                      paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="rgba(255,255,255,0)",
                      font=dict(color="#102a43"))
    st.plotly_chart(fig, use_container_width=True)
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
    <section class="bankedge-hero">
      <div class="bankedge-eyebrow">Markets • Analytics • Research</div>
      <h1>BankEdge</h1>
      <p>Your all-in-one banking-sector market workspace. Track six major Indian bank stocks,
      explore market movements, analyse risk and fundamentals, test portfolio ideas and practise trading.</p>
      <span class="bankedge-chip">📈 Live market watch</span>
      <span class="bankedge-chip">📊 Quantitative insights</span>
      <span class="bankedge-chip">💼 Portfolio tools</span>
    </section>
    """, unsafe_allow_html=True)

    # NMIMS affiliation mark: shown only on the Overview tab.
    from pathlib import Path
    logo_path = Path(__file__).resolve().parent / "nmims_logo.webp"
    if logo_path.exists():
        logo_col, note_col = st.columns([1, 5], vertical_alignment="center")
        with logo_col:
            st.image(str(logo_path), width=125)
        with note_col:
            st.caption("Developed by students of SVKM's NMIMS (Deemed-to-be University).")

    st.subheader("Market Overview")
    st.markdown('<div class="bankedge-section-note">Key indices, volatility and global indicators at a glance.</div>', unsafe_allow_html=True)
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
    st.title("Bank Stock Analysis")
    st.caption("Compare all six banks first, then explore detailed metrics for the selected bank.")
    st.markdown("---")

    st.subheader("All-Bank Performance & Risk Comparison")
    st.caption("One-year metrics calculated from Yahoo Finance daily closing prices. Risk-free rate is taken from the sidebar.")
    comparison_rows = []
    normalized_prices = {}
    for bank_name, bank_symbol in BANKS.items():
        metrics = bank_metrics(bank_symbol, rf)
        if metrics is not None:
            comparison_rows.append([
                bank_name, f"₹{metrics['price']:,.2f}", f"{metrics['day_change']:+.2f}%",
                f"{metrics['return']:.2f}%", f"{metrics['volatility']:.2f}%",
                "n/a" if not np.isfinite(metrics["sharpe"]) else f"{metrics['sharpe']:.2f}",
                f"{metrics['drawdown']:.2f}%", f"{metrics['var95']:.2f}%",
                "n/a" if not np.isfinite(metrics["beta"]) else f"{metrics['beta']:.2f}",
                "n/a" if not np.isfinite(metrics["rsi"]) else f"{metrics['rsi']:.1f}", metrics["trend"]
            ])
        else:
            comparison_rows.append([bank_name, "No data", "No data", "—", "—", "—", "—", "—", "—", "—", "—"])
        bank_history = history(bank_symbol, "1y", "1d")
        if not bank_history.empty:
            normalized_prices[bank_name] = bank_history["Close"] / bank_history["Close"].dropna().iloc[0] * 100

    if comparison_rows:
        table(
            ["Bank", "Last Price", "Day Change", "1Y Return", "Volatility", "Sharpe", "Max drawdown", "1-day VaR 95%", "Beta", "RSI", "Trend"],
            comparison_rows
        )
    else:
        st.info("Bank comparison data is temporarily unavailable. Please try refreshing.")

    if len(normalized_prices) >= 2:
        st.subheader("Indexed Bank Share-Price Performance")
        indexed = pd.DataFrame(normalized_prices).dropna(how="all")
        st.line_chart(indexed, use_container_width=True)
        st.caption("Each series starts at 100 to make percentage performance comparable.")

    st.markdown("---")
    st.subheader(f"Detailed Analysis — {name}")
    d = history(symbol, "1y", "1d")
    if len(d) < 60:
        st.info("Not enough price history to analyse this stock.")
    else:
        close = d.Close
        ret = close.pct_change().dropna()
        total = (close.iloc[-1] / close.iloc[0] - 1) * 100
        vol = ret.std() * np.sqrt(252)
        sharpe = ((ret.mean() * 252 - rf) / vol) if vol > 0 else np.nan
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
        c.metric("Sharpe ratio", "n/a" if not np.isfinite(sharpe) else f"{sharpe:.2f}")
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
        # Selected-stock scenario analysis belongs in the Stock Analysis tab.
        st.markdown("---")
        st.subheader(f"Stock Scenario Analysis — {name}")
        st.caption("Illustrative one-month scenarios based on the selected bank's trailing one-year daily returns; these are stress tests, not forecasts.")
        stock_scenario_returns = ret.dropna()
        if len(stock_scenario_returns) < 20:
            st.info("Insufficient daily observations for stock scenario analysis.")
        else:
            stock_current_price = float(close.iloc[-1])
            stock_days = 21
            stock_expected = float(stock_scenario_returns.mean() * stock_days)
            stock_month_vol = float(stock_scenario_returns.std() * np.sqrt(stock_days))
            stock_scenarios = []
            for scenario_label, z in [("Severe downside (-2σ)", -2), ("Downside (-1σ)", -1),
                                      ("Base case", 0), ("Upside (+1σ)", 1), ("Strong upside (+2σ)", 2)]:
                scenario_return = stock_expected + z * stock_month_vol
                scenario_price = stock_current_price * (1 + scenario_return)
                stock_scenarios.append([scenario_label, round(scenario_return * 100, 2),
                                        round(scenario_price, 2), round(scenario_price-stock_current_price, 2)])
            sm1, sm2, sm3 = st.columns(3)
            sm1.metric("Latest available close", f"₹{stock_current_price:,.2f}")
            sm2.metric("Expected 1-month return (historical mean)", f"{stock_expected*100:.2f}%")
            sm3.metric("Estimated 1-month volatility", f"{stock_month_vol*100:.2f}%")
            table(["Scenario", "Illustrative return (%)", "Implied price (₹)", "Change (₹)"], stock_scenarios)
            stock_scenario_fig = go.Figure(go.Bar(
                x=[r[0] for r in stock_scenarios], y=[r[2] for r in stock_scenarios],
                marker_color=[DOWN, DOWN, "#627d98", UP, UP], text=[f"₹{r[2]:,.2f}" for r in stock_scenarios],
                textposition="outside", name="Scenario price"))
            stock_scenario_fig.add_hline(y=stock_current_price, line_dash="dash", line_color="#102a43",
                                         annotation_text=f"Current ₹{stock_current_price:,.2f}")
            stock_scenario_fig.update_layout(title=f"{name}: one-month stock scenarios", yaxis_title="Implied price (₹)",
                showlegend=False, paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="rgba(255,255,255,0)",
                font=dict(color="#102a43"), margin=dict(t=65, l=15, r=15, b=15))
            st.plotly_chart(stock_scenario_fig, use_container_width=True)
            stock_shock = st.slider(f"Custom stress test for {name} (%)", -30.0, 30.0, 0.0, 1.0,
                                    help="User-defined what-if price shock; not a forecast.")
            shocked_stock_price = stock_current_price * (1 + stock_shock / 100)
            sc1, sc2, sc3 = st.columns(3)
            sc1.metric("Hypothetical shock", f"{stock_shock:+.1f}%")
            sc2.metric("Stressed share price", f"₹{shocked_stock_price:,.2f}")
            sc3.metric("Impact on 100 shares", f"₹{(shocked_stock_price-stock_current_price)*100:+,.2f}")

        # ---------- ARCH / GARCH volatility modelling ----------
        st.markdown("---")
        st.subheader(f"ARCH / GARCH Volatility Model — {name}")
        st.caption(
            "A GARCH(1,1) model estimates time-varying volatility from historical daily returns. "
            "The 21-trading-day output is a statistical risk estimate, not a price or return prediction."
        )
        garch_returns = (ret.dropna().tail(750) * 100).astype(float)
        if len(garch_returns) < 100:
            st.info("At least 100 daily return observations are required for a meaningful ARCH/GARCH fit.")
        else:
            try:
                with st.spinner("Estimating ARCH and GARCH volatility models..."):
                    # ARCH(1): volatility responds to the previous squared shock.
                    arch_fit = arch_model(
                        garch_returns, mean="Constant", vol="ARCH", p=1,
                        dist="normal", rescale=False
                    ).fit(disp="off", show_warning=False)
                    # GARCH(1,1): adds persistence through the previous conditional variance.
                    garch_fit = arch_model(
                        garch_returns, mean="Constant", vol="GARCH", p=1, q=1,
                        dist="normal", rescale=False
                    ).fit(disp="off", show_warning=False)

                arch_forecast = arch_fit.forecast(horizon=21, reindex=False)
                garch_forecast = garch_fit.forecast(horizon=21, reindex=False)
                arch_21d_vol = float(np.sqrt(arch_forecast.variance.iloc[-1].sum()))
                garch_21d_vol = float(np.sqrt(garch_forecast.variance.iloc[-1].sum()))
                garch_annual_vol = float(np.sqrt(garch_fit.conditional_volatility.iloc[-1] ** 2 * 252))
                params = garch_fit.params
                alpha = float(params.get("alpha[1]", np.nan))
                beta = float(params.get("beta[1]", np.nan))
                persistence = alpha + beta if np.isfinite(alpha) and np.isfinite(beta) else np.nan

                gm1, gm2, gm3 = st.columns(3)
                gm1.metric("ARCH(1) 21-day volatility", f"{arch_21d_vol:.2f}%")
                gm2.metric("GARCH(1,1) 21-day volatility", f"{garch_21d_vol:.2f}%")
                gm3.metric("GARCH annualised current volatility", f"{garch_annual_vol:.2f}%")

                garch_table = [
                    ["Constant mean (μ)", float(params.get("mu", np.nan))],
                    ["Long-run variance component (ω)", float(params.get("omega", np.nan))],
                    ["ARCH coefficient (α₁)", alpha],
                    ["GARCH coefficient (β₁)", beta],
                    ["Volatility persistence (α₁ + β₁)", persistence],
                    ["AIC", float(garch_fit.aic)],
                    ["BIC", float(garch_fit.bic)],
                ]
                table(["GARCH(1,1) parameter / statistic", "Estimated value"],
                      [[k, f"{v:.6f}" if np.isfinite(v) else "n/a"] for k, v in garch_table])

                vol_frame = pd.DataFrame({
                    "ARCH(1) conditional volatility (%)": arch_fit.conditional_volatility,
                    "GARCH(1,1) conditional volatility (%)": garch_fit.conditional_volatility,
                }, index=garch_returns.index)
                vol_frame = vol_frame.tail(180)
                st.line_chart(vol_frame, use_container_width=True)
                st.caption(
                    "Interpretation: α measures the immediate effect of market shocks; β measures volatility persistence. "
                    "A high α + β indicates that volatility shocks may fade slowly. Values close to or above 1 "
                    "require particular caution when interpreting the model."
                )
                if np.isfinite(persistence) and persistence >= 1:
                    st.warning("Estimated GARCH persistence is at or above 1. Treat the fitted volatility forecast with caution.")
                elif np.isfinite(persistence) and persistence > 0.95:
                    st.warning("Volatility persistence is very high; shocks may take a long time to decay.")
            except Exception as exc:
                st.warning(f"ARCH/GARCH estimation could not be completed for {name}: {exc}")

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
    st.caption("Practise buying and selling the six supported bank stocks with virtual money. No real orders are placed.")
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
    st.caption("Build and compare portfolios using Bank of Baroda, Union Bank, Central Bank, UCO Bank, SBI and HDFC Bank.")
    st.subheader("Portfolio Inputs")
    picks = st.multiselect("Bank stocks", list(BANKS), default=list(BANKS))
    years = st.radio("History", ["1y", "5y"], index=1, horizontal=True)
    series = {p: history(STOCKS[p], years, "1d") for p in picks}
    series = {p: x.Close for p, x in series.items() if not x.empty}
    returns = pd.DataFrame(series).pct_change(fill_method=None).dropna()
    portfolio_weights = None
    if len(series) < 2 or len(returns) < 60:
        st.info("Choose at least two stocks with enough shared history.")
    else:
        mu, cov = returns.mean().values * 252, returns.cov().values * 252
        w = np.random.default_rng(42).dirichlet(np.ones(len(series)), 5000)
        r = w @ mu
        v = np.sqrt(np.einsum("ij,jk,ik->i", w, cov, w))
        s = (r - rf) / v
        best, safest = s.argmax(), v.argmin()
        portfolio_weights = w[best]
        st.subheader("Optimal Asset Allocation")
        table(["Stock", "Max Sharpe weight %", "Min volatility weight %"],
              [[p, round(w[best, i] * 100, 1), round(w[safest, i] * 100, 1)] for i, p in enumerate(series)])
        st.subheader("Efficient Frontier")
        fig = go.Figure(go.Scatter(x=v * 100, y=r * 100, mode="markers", name="Portfolios",
                                   marker=dict(color=s, colorscale="Viridis", showscale=True, size=4)))
        fig.add_trace(go.Scatter(x=[v[best] * 100], y=[r[best] * 100], mode="markers", name="Max Sharpe",
                                 marker=dict(symbol="star", size=18, color=DOWN)))
        fig.update_layout(
            xaxis_title="Volatility %", yaxis_title="Annual return %",
            legend=dict(orientation="h"),
            paper_bgcolor="rgba(255,255,255,0)",
            plot_bgcolor="rgba(255,255,255,0)",
            font=dict(color="#102a43")
        )
        st.plotly_chart(fig)
        st.caption("Weights are chosen on past data, so this is not a forecast.")

    # Portfolio-level scenario analysis uses the selected portfolio basket, not the sidebar stock.
    st.divider()
    st.subheader("Portfolio Scenario Analysis")
    st.caption("One-month portfolio stress scenarios are calculated from the combined daily returns of the selected bank-stock basket.")
    if len(series) < 2 or len(returns) < 20:
        st.info("Select at least two banks with 20 or more overlapping daily return observations to run portfolio scenario analysis.")
    else:
        # Use max-Sharpe weights when optimisation is available; otherwise use equal weights.
        if portfolio_weights is not None and len(portfolio_weights) == len(returns.columns):
            weight_method = "Max-Sharpe simulated allocation"
        else:
            portfolio_weights = np.repeat(1 / len(returns.columns), len(returns.columns))
            weight_method = "Equal-weight allocation (optimisation unavailable)"
        portfolio_daily_returns = returns @ portfolio_weights
        portfolio_daily_returns = portfolio_daily_returns.dropna()
        if len(portfolio_daily_returns) < 20:
            st.info("Not enough overlapping portfolio returns for scenario analysis.")
        else:
            horizon_days = 21
            portfolio_expected = float(portfolio_daily_returns.mean() * horizon_days)
            portfolio_month_vol = float(portfolio_daily_returns.std() * np.sqrt(horizon_days))
            initial_value = st.number_input("Hypothetical portfolio value (₹)", min_value=1000.0,
                                            max_value=100000000.0, value=1000000.0, step=50000.0)
            portfolio_scenarios = []
            for scenario_label, z in [("Severe downside (-2σ)", -2), ("Downside (-1σ)", -1),
                                      ("Base case", 0), ("Upside (+1σ)", 1), ("Strong upside (+2σ)", 2)]:
                scenario_return = portfolio_expected + z * portfolio_month_vol
                scenario_value = initial_value * (1 + scenario_return)
                portfolio_scenarios.append([scenario_label, round(scenario_return*100, 2),
                                            round(scenario_value, 2), round(scenario_value-initial_value, 2)])
            pm1, pm2, pm3 = st.columns(3)
            pm1.metric("Portfolio basket", f"{len(returns.columns)} banks")
            pm2.metric("Allocation method", weight_method)
            pm3.metric("Estimated 1-month volatility", f"{portfolio_month_vol*100:.2f}%")
            table(["Scenario", "Illustrative return (%)", "Portfolio value (₹)", "P/L vs initial value (₹)"],
                  portfolio_scenarios)
            portfolio_scenario_fig = go.Figure(go.Bar(
                x=[r[0] for r in portfolio_scenarios], y=[r[2] for r in portfolio_scenarios],
                marker_color=[DOWN, DOWN, "#627d98", UP, UP],
                text=[f"₹{r[2]:,.0f}" for r in portfolio_scenarios], textposition="outside",
                name="Scenario portfolio value"))
            portfolio_scenario_fig.add_hline(y=initial_value, line_dash="dash", line_color="#102a43",
                                              annotation_text=f"Initial ₹{initial_value:,.0f}")
            portfolio_scenario_fig.update_layout(title="Selected portfolio: one-month stress scenarios",
                yaxis_title="Hypothetical portfolio value (₹)", showlegend=False,
                paper_bgcolor="rgba(255,255,255,0)", plot_bgcolor="rgba(255,255,255,0)",
                font=dict(color="#102a43"), margin=dict(t=65, l=15, r=15, b=15))
            st.plotly_chart(portfolio_scenario_fig, use_container_width=True)
            portfolio_shock = st.slider("Custom portfolio return shock (%)", -30.0, 30.0, 0.0, 1.0,
                                         help="Applies a user-defined shock to the hypothetical portfolio value; not a forecast.")
            shocked_portfolio_value = initial_value * (1 + portfolio_shock / 100)
            pc1, pc2, pc3 = st.columns(3)
            pc1.metric("Hypothetical portfolio shock", f"{portfolio_shock:+.1f}%")
            pc2.metric("Stressed portfolio value", f"₹{shocked_portfolio_value:,.2f}")
            pc3.metric("Portfolio impact", f"₹{shocked_portfolio_value-initial_value:+,.2f}")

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
        st.caption("The fixed price-change figures below are from the original four-bank research output; HDFC Bank is included in live analysis and portfolio tools, but was not part of that saved result set.")
        bars("Original research price change by bank", ["Bank of Baroda", "Union Bank", "Central Bank", "UCO Bank"],
             {"1 year %": [6.4, 39.1, -8.1, -18.5], "5 years %": [340.2, 484.7, 63.7, 90.9]})
        st.warning("No trading rule beat buy-and-hold on return. The 1-year optimum (100% Union) is unstable.")
    st.subheader("Saved Five-Stock Portfolio Analysis")
    with st.expander("Original five-stock portfolio results"):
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
        st.info("This saved report section contains historical portfolio outputs. "
                "Use the live Bank Stock Analysis tab for updated bank-wise market metrics.")


elif page == PAGES[6]:
    # ---------- About BankEdge ----------
    st.title("About BankEdge")
    st.subheader("Analyse. Optimise. Invest.")
    st.markdown("---")

    logo_col, team_col = st.columns([1, 2], gap="large", vertical_alignment="center")
    with logo_col:
        st.markdown("""
        <div style="min-height:250px;display:flex;flex-direction:column;align-items:center;justify-content:center;">
          <div style="font-size:100px;line-height:1;font-weight:900;letter-spacing:-10px;
                      color:#102a43;position:relative;">
            B<span style="color:#0f9d76;">↗</span>
          </div>
          <div style="font-size:2rem;font-weight:850;letter-spacing:-1.5px;color:#102a43;">
            Bank<span style="color:#0f9d76;">Edge</span>
          </div>
          <div style="font-size:.82rem;letter-spacing:.16em;text-transform:uppercase;
                      color:#627d98;margin-top:8px;">Banking & Portfolio Analytics</div>
        </div>
        """, unsafe_allow_html=True)

    with team_col:
        st.markdown("### Project Team")
        team_members = [
            "Sai Sampath Dharmapuri",
            "Shruti Agarwal",
            "Vishnu Sharan Ramadas",
            "Ashwin KN",
            "Hifa K",
        ]
        for member in team_members:
            st.markdown(f"- {member}")

        st.markdown("### Faculty Guide")
        st.markdown("""
        <div style="background:#ffffff;border:1px solid #e5edf3;border-radius:14px;
                    padding:18px 20px;box-shadow:0 4px 14px rgba(16,42,67,.045);">
          <div style="font-size:1.05rem;font-weight:750;color:#102a43;">
            Dr. Neha Chhabra Roy
          </div>
          <div style="color:#627d98;margin-top:5px;">Faculty Guide</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### About the Platform")
    st.markdown(
        "**BankEdge** is an integrated banking and financial analytics platform "
        "developed to bring market monitoring, bank-equity research and portfolio "
        "decision-support tools together in one accessible workspace. The platform "
        "is designed to make financial data easier to explore and interpret by "
        "combining market information with analytical methods commonly used in "
        "investment research and risk management."
    )
    st.markdown(
        "Rather than looking at a bank stock or a portfolio through a single "
        "measure, BankEdge encourages a broader view of performance and risk. "
        "Users can monitor market movements, examine individual bank stocks, "
        "study changes in volatility, test hypothetical trades and evaluate how "
        "different portfolio choices may behave under alternative market conditions. "
        "The aim is to connect these activities in one workflow, from observing "
        "market data to interpreting results and comparing possible decisions."
    )

    st.markdown("### What the platform offers")
    feature_cols = st.columns(2, gap="large")
    feature_cards = [
        ("📡 Market Monitoring", "A consolidated view of selected market indices and financial indicators to help users follow market direction and changing conditions."),
        ("🏦 Bank-Stock Analysis", "Tools to explore selected banking stocks, review price behaviour and compare relevant performance and risk measures."),
        ("📉 Volatility Modelling", "ARCH and GARCH-based analysis to examine time-varying volatility, understand volatility persistence and generate model-based forecasts."),
        ("📝 Paper Trading", "A simulated trading environment for recording hypothetical trades and observing how a strategy may perform without placing actual market orders."),
        ("💼 Portfolio Optimisation", "Portfolio-level analysis to compare allocations and assess the relationship between expected return, volatility and risk-adjusted performance."),
        ("🧭 Scenario Analysis", "What-if analysis at stock and portfolio level to explore how changes in assumptions or market conditions can affect potential outcomes."),
    ]
    for i, (heading, description) in enumerate(feature_cards):
        with feature_cols[i % 2]:
            st.markdown(
                f"<div style='background:#ffffff;border:1px solid #e5edf3;border-radius:14px;"
                f"padding:17px 19px;margin:0 0 13px 0;min-height:125px;"
                f"box-shadow:0 4px 14px rgba(16,42,67,.035);'>"
                f"<div style='font-size:1.02rem;font-weight:750;color:#102a43;margin-bottom:7px;'>{heading}</div>"
                f"<div style='color:#526779;line-height:1.55;'>{description}</div></div>",
                unsafe_allow_html=True,
            )

    st.markdown("### How BankEdge supports analysis")
    st.write(
        "The platform brings together descriptive market information and "
        "quantitative techniques. Market monitoring and stock analysis help "
        "establish the context; volatility models add a view of changing risk; "
        "paper trading provides a space to practise and track hypothetical "
        "decisions; and portfolio optimisation and scenario analysis help users "
        "compare alternatives at the individual-stock and portfolio levels. "
        "Together, these components are intended to support a structured process "
        "of exploration, evaluation and learning."
    )

    st.markdown("### Purpose and intended use")
    st.write(
        "BankEdge is intended for students, learners and users interested in "
        "banking-sector markets, quantitative finance and portfolio analytics. "
        "It can be used to understand how financial indicators are interpreted, "
        "how volatility models are applied, and how portfolio decisions can be "
        "evaluated using data-driven methods. The platform is an analytical and "
        "educational aid: its outputs should be interpreted alongside the "
        "underlying assumptions, data quality and broader market context."
    )
    st.info(
        "**Important note:** BankEdge is an academic analytics project. Market "
        "data may be delayed or incomplete, model outputs depend on the selected "
        "data and assumptions, and simulated results do not represent actual "
        "trading performance. Nothing on the platform should be treated as "
        "personalised investment advice or a recommendation to buy or sell a security."
    )
