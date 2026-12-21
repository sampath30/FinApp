import pandas as pd
import streamlit as st

st.set_page_config(page_title="Indian Banking & Markets Analytics", page_icon="📊", layout="wide")

def table(cols, rows):
    st.dataframe(pd.DataFrame(rows, columns=cols), hide_index=True, use_container_width=True)

def metrics(items):
    for col, (label, value) in zip(st.columns(len(items)), items):
        col.metric(label, value)

def notes(techniques, finding, caveat):
    st.markdown(f"**Techniques used:** {techniques}")
    st.success(finding)
    st.warning(caveat)

def bars(title, labels, series):
    st.subheader(title)
    st.bar_chart(pd.DataFrame(series, index=labels), stack=False, horizontal=True)

M = ["Logistic regression", "Decision tree", "Random forest"]

st.sidebar.title("📊 Analytics Navigation")
page = st.sidebar.radio("Go to", ["Overview", "Concentrix Persistency", "Candidate Joining", "Bank ML Models", "Portfolio, ARDL & Trading", "Five-Stock Portfolio", "Data & Sources"])
st.sidebar.caption("Indian banking, equity and macroeconomic analytics")

if page == "Overview":
    st.title("Indian Banking & Markets Analytics")
    st.write("Explore the results and techniques from five analytics reports: insurance persistency, "
             "candidate joining, bank return prediction and portfolio analysis.")
    metrics([("Reports", "5"), ("Insurance renewals", "24,399"), ("Candidate records", "9,011"), ("Bank-year records", "40")])
    left, right = st.columns(2)
    with left:
        st.header("Customer analytics")
        st.markdown("- Concentrix insurance persistency\n- FRAUDANA candidate joining\n- Segment analysis and feature importance")
        st.header("Portfolio & ARDL")
        st.markdown("- Four public-sector banks and five stocks\n- One-year and five-year samples\n- Optimisation, bounds tests and trading rules")
    with right:
        st.header("Bank fundamentals")
        st.markdown("- Bank of Baroda, Union Bank, Central Bank of India and UCO Bank\n- Profitability, asset quality, capital and liquidity indicators")
        st.header("Model lab")
        st.markdown("- Logistic regression, decision tree and random forest\n- Holdout and leave-one-out evaluation")

elif page == "Concentrix Persistency":
    st.title("Concentrix Persistency")
    metrics([("Persistency", "92.0%"), ("Premium value lost", "19.4%"), ("Best AUC", "0.902")])
    notes("Segment analysis, median imputation with missing flags, logistic regression, decision tree, random forest, AUC, KS, decile analysis",
          "Payment history is the strongest signal. Prioritise calls by risk score.",
          "The 30-day persistency window is an assumption. Results show association, not cause.")
    df = [["Logistic regression", 0.884, 0.614, 85.4, 73.7],
          ["Decision tree", 0.883, 0.631, 89.0, 71.2],
          ["Random forest", 0.902, 0.646, 84.5, 79.4]]
    table(["Model", "AUC", "KS", "Accuracy %", "Lapse recall %"], df)
    bars("Model comparison", M, {"AUC": [0.884, 0.883, 0.902], "KS": [0.614, 0.631, 0.646]})
    bars("Persistency by payment mode", ["Monthly", "Quarterly", "Half-yearly", "Annual"], {"Persistency %": [98.0, 90.0, 86.1, 79.7]})
    bars("Lapse rate by risk decile (1 = riskiest, logistic)", [f"{i:02d}" for i in range(1, 11)],
         {"Lapse %": [50.3, 13.5, 6.6, 4.3, 3.2, 3.3, 1.4, 0.4, 0.8, 0.5]})
    bars("Random forest importance", ["Days past due", "History missing", "Monthly payment", "Premium", "Tenure", "ECS", "Cibil"],
         {"Importance %": [35.3, 31.6, 11.0, 7.5, 5.9, 4.5, 1.1]})

elif page == "Candidate Joining":
    st.title("Candidate Joining")
    metrics([("Candidates", "9,011"), ("Joined", "81.3%"), ("Best ROC-AUC", "0.763")])
    notes("Stratified 80:20 split, imputation, scaling, one-hot encoding, class weights, logistic regression, decision tree, random forest",
          "Random forest ranks best; logistic regression catches the most non-joiners.",
          "'Relocate actual' may leak the outcome. Retrain without it.")
    table(["Model", "Accuracy %", "ROC-AUC", "PR-AUC", "Non-joiner recall %", "Macro F1"],
          [["Logistic regression", 62.95, 0.734, 0.927, 70.62, 0.572],
           ["Decision tree", 67.61, 0.739, 0.916, 67.36, 0.605],
           ["Random forest", 80.20, 0.763, 0.935, 38.87, 0.652]])
    bars("Recall by class", M, {"Joiners %": [61.19, 67.67, 89.70], "Non-joiners %": [70.62, 67.36, 38.87]})
    bars("Random forest importance", ["Offer acceptance time", "Hike offered", "Hike expected", "CTC difference", "Notice period"],
         {"Importance": [0.1214, 0.0995, 0.0973, 0.0831, 0.0778]})

elif page == "Bank ML Models":
    st.title("Bank ML Models")
    metrics([("Bank-years", "40"), ("Best accuracy", "77.5%"), ("Significant indicators", "0")])
    notes("Leave-one-out cross-validation, logistic regression, decision tree, random forest, Benjamini-Hochberg correction",
          "Decision tree performed best. ROA and ROE show the strongest unadjusted links.",
          "Small sample: exploratory only, not investment advice.")
    table(["Model", "Accuracy %", "Balanced accuracy %", "F1", "ROC-AUC"],
          [["Logistic regression", 60.0, 60.1, 0.619, 0.649],
           ["Decision tree", 77.5, 78.0, 0.780, 0.715],
           ["Random forest", 65.0, 64.1, 0.696, 0.669]])
    bars("Model comparison", M, {"Accuracy": [0.600, 0.775, 0.650], "ROC-AUC": [0.649, 0.715, 0.669]})
    bars("Random forest importance", ["ROA", "ROE", "NNPA", "GNPA", "Net profit"],
         {"Importance": [0.109, 0.107, 0.104, 0.102, 0.095]})

elif page == "Portfolio, ARDL & Trading":
    st.title("Portfolio, ARDL & Trading")
    metrics([("5Y max-Sharpe (BoB / Union)", "46.3 / 53.7"), ("Sharpe", "0.82"), ("BoB 5Y return", "340.2%")])
    notes("Markowitz optimisation, ADF test, ARDL with bounds test, moving-average 5/20 crossover, ARDL forecast trading rule",
          "No trading rule beat buy-and-hold on return.",
          "All four banks rose over five years. The 1-year optimum (100% Union) is unstable.")
    table(["Measure", "1 year", "5 years"],
          [["Bounds test F", "1.89 (no link)", "2.88 (inconclusive)"],
           ["Test window: buy-and-hold", "27.0%", "35.0%"],
           ["Test window: ARDL rule", "10.1%", "16.3%"],
           ["Full sample: SMA 5/20", "-0.2%", "79.7%"]])
    bars("Price change by bank", ["Bank of Baroda", "Central Bank", "UCO Bank", "Union Bank"],
         {"1 year %": [6.4, -8.1, -18.5, 39.1], "5 years %": [340.2, 63.7, 90.9, 484.7]})
    bars("Trading rules: test window return", ["1 year", "5 years"],
         {"Buy-and-hold %": [27.0, 35.0], "ARDL rule %": [10.1, 16.3]})

elif page == "Five-Stock Portfolio":
    st.title("Five-Stock Portfolio")
    metrics([("5Y max-Sharpe return", "21.7%"), ("Sharpe", "0.95"), ("NIFTY 50 return", "8.9%")])
    notes("Equal weight, minimum variance, maximum Sharpe, risk parity, VaR, drawdown, efficient frontier, ADF, ARDL bounds test, diagnostics",
          "Sun Pharma and SBI gave the best return for risk.",
          "Weights were chosen on past data, so this is not a forecast.")
    period = st.radio("Window", ["5 years", "1 year"], horizontal=True)
    data = {"5 years": [["Equal weight", 9.1, 15.2, 0.22], ["Min variance", 11.5, 14.1, 0.41],
                        ["Max Sharpe", 21.7, 16.7, 0.95], ["Risk parity", 9.9, 14.6, 0.28], ["NIFTY 50", 8.9, 13.8, 0.23]],
            "1 year": [["Equal weight", 1.1, 17.5, -0.24], ["Min variance", 9.6, 15.8, 0.27],
                       ["Max Sharpe", 21.5, 18.3, 0.89], ["Risk parity", 3.6, 16.6, -0.10], ["NIFTY 50", -0.3, 14.9, -0.38]]}
    table(["Portfolio", "Return %", "Volatility %", "Sharpe"], data[period])
    chart = pd.DataFrame(data[period], columns=["Portfolio", "Return %", "Volatility %", "Sharpe"]).set_index("Portfolio")
    bars("Return and volatility", chart.index, chart[["Return %", "Volatility %"]].to_dict("list"))
    bars("Sharpe ratio", chart.index, {"Sharpe": chart["Sharpe"].tolist()})

else:
    st.title("Data & Sources")
    table(["Report", "Data"], [
        ["Concentrix", "Ivey Publishing spreadsheet W25823"],
        ["Candidate joining", "FRAUDANA.xlsx (Q5 sheet) and completed analysis workbook"],
        ["Bank ML", "BOB, Union, CBI, UCO Bank Bloomberg Data.xlsx"],
        ["Portfolio, ARDL and trading", "Daily adjusted closing prices for four NSE banks"],
        ["Five-stock portfolio", "Stock, index and macro data up to 18 December 2026"]])
    st.caption("Figures are as reported in the five documents. Academic analysis, not investment advice.")
