import streamlit as st

st.set_page_config(
    page_title="Indian Banking & Markets Analytics",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

home = st.Page("app_pages/overview.py", title="Overview", icon=":material/dashboard:", default=True)
market = st.Page("app_pages/market.py", title="Markets & Macro", icon=":material/monitoring:")
lags = st.Page("app_pages/lag_analysis.py", title="Bank Lag Analysis", icon=":material/timeline:")
banks = st.Page("app_pages/banking.py", title="Bank Fundamentals", icon=":material/account_balance:")
models = st.Page("app_pages/model_lab.py", title="Model Lab", icon=":material/psychology:")
quality = st.Page("app_pages/data_quality.py", title="Data & Sources", icon=":material/fact_check:")

pg = st.navigation([home, market, lags, banks, models, quality])
st.sidebar.caption("Indian banking, equity and macroeconomic analytics")
pg.run()
