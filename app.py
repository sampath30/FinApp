from pathlib import Path
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score, accuracy_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

st.set_page_config(page_title="Indian Banking & Markets Analytics", page_icon="📊", layout="wide")

# Resolve workbook locations whether this file is deployed at the repository root
# or run from a different working directory.
BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
if not DATA_DIR.exists():
    DATA_DIR = BASE_DIR

def find_file(*names):
    for name in names:
        candidate = DATA_DIR / name
        if candidate.exists():
            return candidate
    raise FileNotFoundError(
        f"Could not find any of {', '.join(names)}. Put the Excel workbooks in a folder named 'data' beside app.py."
    )

@st.cache_data(show_spinner=False)
def market_data():
    df = pd.read_excel(find_file("data_used.xlsx"))
    if "Date" not in df.columns:
        raise ValueError("data_used.xlsx must contain a 'Date' column.")
    df["Date"] = pd.to_datetime(df["Date"], errors="coerce")
    return df.dropna(subset=["Date"]).sort_values("Date")

@st.cache_data(show_spinner=False)
def lag_data():
    path = find_file("Banks_lag_values.xlsx")
    book = pd.ExcelFile(path)
    result = {}
    for sheet in book.sheet_names:
        frame = pd.read_excel(book, sheet_name=sheet)
        if "Date" in frame.columns:
            frame["Date"] = pd.to_datetime(frame["Date"], errors="coerce")
            frame = frame.dropna(subset=["Date"]).sort_values("Date")
        result[sheet] = frame
    return result

def matrix_sheet(path, sheet, header_row):
    raw = pd.read_excel(path, sheet_name=sheet, header=None)
    headers = raw.iloc[header_row].tolist()
    frame = raw.iloc[header_row + 1:].copy()
    frame.columns = headers
    return frame

@st.cache_data(show_spinner=False)
def bank_data():
    path = find_file("bank_fundamentals.xlsx", "BOB, Union, CBI, UCO Bank Bloomberg Data(1).xlsx")
    bob = pd.read_excel(path, sheet_name="BOB Data")
    cbi = pd.read_excel(path, sheet_name="CBI Data")
    frames = []
    for frame, bank in [(bob, "Bank of Baroda"), (cbi, "Central Bank of India")]:
        temp = frame.copy()
        temp["Bank"] = bank
        frames.append(temp)

    # Union Bank: metadata/header occupy the first three rows.
    u = matrix_sheet(path, "Union Bank Data", 2)
    if "Variable" in u.columns:
        u = u[u["Variable"].notna()].copy()
        year_cols = [c for c in u.columns if isinstance(c, str) and c.startswith("FY")]
        id_cols = [c for c in ["Code", "Variable", "Unit"] if c in u.columns]
        melted = u[id_cols + year_cols].melt(id_vars=id_cols, var_name="Fiscal Year", value_name="Value")
        wide = melted.pivot_table(index="Fiscal Year", columns="Variable", values="Value", aggfunc="first").reset_index()
        wide.columns.name = None
        wide["Bank"] = "Union Bank of India"
        wide = wide.rename(columns={
            "Total assets":"Total Assets (₹ Cr)", "Total deposits":"Total Deposits (₹ Cr)",
            "Gross loans / advances":"Gross Advances (₹ Cr)", "Net income":"Net Profit (₹ Cr)",
            "Return on assets (ROA)":"ROA (%)", "Return on equity (ROE)":"ROE (%)",
            "Net interest margin (NIM)":"NIM (%)", "Cost-to-income ratio":"Cost-to-Income (%)",
            "Gross NPA ratio":"GNPA (%)", "Net NPA ratio":"NNPA (%)",
            "Capital adequacy ratio / CRAR":"CRAR (%)", "CET1 ratio":"CET1 (%)",
            "Loan-to-deposit ratio":"Loan-to-Deposit (%)", "Liquidity coverage ratio":"LCR (%)",
            "Market capitalization":"Market Cap (₹ Cr)"
        })
        frames.append(wide)

    # UCO Bank: introductory notes occupy rows 1-8; row 9 is the table header.
    uco = matrix_sheet(path, "UCO Data", 8)
    variable_col = next((c for c in uco.columns if str(c).strip().lower() == "variable"), None)
    if variable_col is not None:
        uco = uco[uco[variable_col].notna()].copy()
        years = [c for c in uco.columns if isinstance(c, str) and c.startswith("FY")]
        melted = uco[[variable_col] + years].melt(id_vars=variable_col, var_name="Fiscal Year", value_name="Value")
        wide = melted.pivot_table(index="Fiscal Year", columns=variable_col, values="Value", aggfunc="first").reset_index()
        wide.columns.name = None
        wide["Bank"] = "UCO Bank"
        wide = wide.rename(columns={
            "Total Assets":"Total Assets (₹ Cr)", "Total Deposits":"Total Deposits (₹ Cr)",
            "Gross Advances":"Gross Advances (₹ Cr)", "Net Profit":"Net Profit (₹ Cr)",
            "ROA":"ROA (%)", "ROE":"ROE (%)", "NIM":"NIM (%)",
            "Gross NPA":"GNPA (%)", "Net NPA":"NNPA (%)", "CRAR":"CRAR (%)"
        })
        frames.append(wide)

    result = pd.concat(frames, ignore_index=True, sort=False)
    if "Fiscal Year" in result:
        result["Fiscal Year"] = result["Fiscal Year"].astype(str)
    return result

st.sidebar.title("📊 Analytics Navigation")
page = st.sidebar.radio(
    "Go to",
    ["Overview", "Markets & Macro", "Bank Lag Analysis", "Bank Fundamentals", "Model Lab", "Data & Sources"]
)
st.sidebar.caption("Indian banking, equity and macroeconomic analytics")

try:
    mkt = market_data()
    lags = lag_data()
    banks = bank_data()
except Exception as exc:
    st.error(f"Data loading error: {exc}")
    st.info("Check that the three Excel workbooks are in the repository's data/ folder, alongside this app.py file.")
    st.stop()

if page == "Overview":
    st.title("Indian Banking & Markets Analytics")
    st.write("Explore market prices, macroeconomic indicators, bank lag structures and annual bank fundamentals from the supplied Excel workbooks.")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Market observations", f"{len(mkt):,}")
    c2.metric("Market series", str(max(0, len(mkt.columns)-1)))
    c3.metric("Lag datasets", str(len(lags)))
    c4.metric("Bank-year records", f"{len(banks):,}")
    left,right = st.columns(2)
    with left:
        st.subheader("Markets & macro")
        st.markdown("- Asian Paints, HDFC Bank, SBI, Sun Pharma, Voltas and NIFTY 50\n- Crude oil, USD/INR, RBI repo rate and CPI\n- Time series, rebased performance and correlations")
        st.subheader("Bank lag analysis")
        st.markdown("- One-year and five-year samples\n- Four public-sector banks\n- Observed values, lag 1 and lag 2")
    with right:
        st.subheader("Bank fundamentals")
        st.markdown("- Bank of Baroda, Union Bank, Central Bank of India and UCO Bank\n- Annual profitability, asset quality, capital and liquidity indicators where available")
        st.subheader("Model lab")
        st.markdown("- Exploratory regression and classification\n- Holdout evaluation and feature importance")
    st.info("Missing source values remain missing; they are not converted to zero.")
    st.subheader("Latest market observations")
    st.dataframe(mkt.tail(10), use_container_width=True, hide_index=True)

elif page == "Markets & Macro":
    st.title("Markets & Macroeconomic Indicators")
    cols = [c for c in mkt.columns if c != "Date"]
    chosen = st.sidebar.multiselect("Select series", cols, default=cols)
    min_date, max_date = mkt.Date.min().date(), mkt.Date.max().date()
    dates = st.date_input("Date range", (min_date, max_date), min_value=min_date, max_value=max_date)
    view = mkt[mkt.Date.between(pd.Timestamp(dates[0]), pd.Timestamp(dates[-1]))] if isinstance(dates, (tuple,list)) and len(dates)==2 else mkt
    if chosen:
        t1,t2,t3 = st.tabs(["Time series","Indexed performance","Correlation"])
        with t1:
            long = view[["Date"]+chosen].melt("Date",var_name="Series",value_name="Value")
            st.plotly_chart(px.line(long,x="Date",y="Value",color="Series"),use_container_width=True)
        with t2:
            idx = view[["Date"]+chosen].copy()
            for col in chosen:
                nonnull = idx[col].dropna()
                if len(nonnull) and nonnull.iloc[0] != 0:
                    idx[col] = idx[col] / nonnull.iloc[0] * 100
            st.plotly_chart(px.line(idx.melt("Date",var_name="Series",value_name="Index"),x="Date",y="Index",color="Series"),use_container_width=True)
            st.caption("Rebased values start at 100; units are not directly comparable.")
        with t3:
            corr = view[chosen].corr()
            st.plotly_chart(px.imshow(corr,text_auto=".2f",zmin=-1,zmax=1,color_continuous_scale="RdBu"),use_container_width=True)
            st.dataframe(corr,use_container_width=True)
        st.download_button("Download filtered CSV",view[["Date"]+chosen].to_csv(index=False).encode(),"market_data.csv","text/csv")
    else:
        st.warning("Select at least one series.")

elif page == "Bank Lag Analysis":
    st.title("Bank Lag Analysis")
    sample_names = list(lags.keys())
    preferred = ["1yr","5yr"]
    sample_names = [x for x in preferred if x in sample_names] + [x for x in sample_names if x not in preferred]
    sample = st.radio("Sample window",sample_names,horizontal=True,format_func=lambda x: "1 year" if x=="1yr" else ("5 years" if x=="5yr" else x))
    df = lags[sample]
    bank_map = {"BANKBARODA.NS":"Bank of Baroda","CENTRALBK.NS":"Central Bank of India","UCOBANK.NS":"UCO Bank","UNIONBANK.NS":"Union Bank"}
    selection = st.multiselect("Banks",list(bank_map.values()),default=list(bank_map.values()))
    measure = st.selectbox("Series",["Observed value","Lag 1","Lag 2"])
    suffix = {"Observed value":"","Lag 1":"_lag1","Lag 2":"_lag2"}[measure]
    mapping = {code:name for code,name in bank_map.items() if name in selection and code+suffix in df.columns}
    if mapping:
        view = df[["Date"]+[code+suffix for code in mapping]].rename(columns={code+suffix:name for code,name in mapping.items()})
        st.caption("Lag columns are used as supplied in the workbook. They refer to previous observed rows.")
        st.plotly_chart(px.line(view,x="Date",y=list(mapping.values())),use_container_width=True)
        bank = st.selectbox("Bank for lag scatter",selection)
        code = next(k for k,v in bank_map.items() if v==bank)
        lag_choice = st.selectbox("Compare current value with",["Lag 1","Lag 2"])
        lag_col = code + ("_lag1" if lag_choice=="Lag 1" else "_lag2")
        if code in df and lag_col in df:
            st.plotly_chart(px.scatter(df,x=lag_col,y=code,trendline="ols",title=f"{bank}: current vs {lag_choice}"),use_container_width=True)
        st.dataframe(view,use_container_width=True,hide_index=True)
        st.download_button("Download lag data",view.to_csv(index=False).encode(),f"bank_lags_{sample}.csv","text/csv")
    else:
        st.warning("No selected bank columns were found in this worksheet.")

elif page == "Bank Fundamentals":
    st.title("Bank Fundamentals")
    st.caption("The four source sheets have different layouts and disclosure coverage. Blank values remain blank.")
    available_banks = sorted(banks.Bank.dropna().unique())
    selection = st.multiselect("Banks",available_banks,default=available_banks)
    numeric_cols = banks.select_dtypes(include="number").columns.tolist()
    preferred = ["ROA (%)","ROE (%)","NIM (%)","Net Profit (₹ Cr)","Total Assets (₹ Cr)","GNPA (%)","NNPA (%)","CRAR (%)"]
    usable = [c for c in preferred if c in numeric_cols and banks[c].notna().any()]
    usable += [c for c in numeric_cols if c not in usable and banks[c].notna().any()]
    if usable and selection:
        metric = st.selectbox("Metric",usable)
        view = banks[banks.Bank.isin(selection)].copy()
        view[metric] = pd.to_numeric(view[metric],errors="coerce")
        plot = view.dropna(subset=[metric])
        if not plot.empty and "Fiscal Year" in plot:
            st.plotly_chart(px.line(plot,x="Fiscal Year",y=metric,color="Bank",markers=True),use_container_width=True)
        else:
            st.info("This metric has no plotted annual observations for the selected banks.")
        st.dataframe(view,use_container_width=True,hide_index=True)
        st.download_button("Download fundamentals CSV",view.to_csv(index=False).encode(),"bank_fundamentals.csv","text/csv")
    else:
        st.warning("No numeric fundamentals are available for this selection.")

elif page == "Model Lab":
    st.title("Exploratory Model Lab")
    st.warning("These are exploratory statistical models, not investment recommendations or causal conclusions.")
    dataset = st.selectbox("Dataset",["Market data","Bank lag data","Bank fundamentals"])
    if dataset == "Market data":
        frame = mkt.copy()
        nums = frame.select_dtypes(include="number").columns.tolist()
        default_target = "NIFTY50" if "NIFTY50" in nums else nums[0]
        target = st.selectbox("Target",nums,index=nums.index(default_target))
        predictors = [c for c in nums if c != target]
    elif dataset == "Bank lag data":
        key = st.selectbox("Lag sample",list(lags.keys()))
        frame = lags[key].copy()
        nums = frame.select_dtypes(include="number").columns.tolist()
        target = st.selectbox("Target",nums)
        predictors = [c for c in nums if c != target]
    else:
        frame = banks.copy()
        nums = [c for c in frame.select_dtypes(include="number").columns if frame[c].notna().sum() >= 5]
        if not nums:
            st.error("No numeric field has enough observations for this analysis.")
            st.stop()
        default_target = "ROA (%)" if "ROA (%)" in nums else nums[0]
        target = st.selectbox("Target",nums,index=nums.index(default_target))
        predictors = [c for c in nums if c != target]
    features = st.multiselect("Predictors",predictors,default=predictors[:min(5,len(predictors))])
    problem = st.radio("Problem type",["Regression","Classification (above/below median)"],horizontal=True)
    if features:
        sample = frame[features+[target]].replace([np.inf,-np.inf],np.nan).dropna()
        st.write(f"Complete-case rows: **{len(sample)}**")
        if len(sample) < 12:
            st.warning("Very small sample. Results may be unstable.")
        if len(sample) >= 8:
            X = sample[features]
            if problem == "Regression":
                y = sample[target]
                X_train,X_test,y_train,y_test = train_test_split(X,y,test_size=0.2,random_state=42)
                model = RandomForestRegressor(n_estimators=250,random_state=42,min_samples_leaf=2)
                model.fit(X_train,y_train)
                pred = model.predict(X_test)
                a,b,c = st.columns(3)
                a.metric("Test R²",f"{r2_score(y_test,pred):.3f}")
                b.metric("MAE",f"{mean_absolute_error(y_test,pred):.4g}")
                c.metric("RMSE",f"{mean_squared_error(y_test,pred)**0.5:.4g}")
                imp = pd.DataFrame({"Feature":features,"Importance":model.feature_importances_}).sort_values("Importance",ascending=False)
                st.plotly_chart(px.bar(imp,x="Importance",y="Feature",orientation="h"),use_container_width=True)
                st.plotly_chart(px.scatter(x=y_test,y=pred,labels={"x":"Actual","y":"Predicted"},title="Holdout actual vs predicted"),use_container_width=True)
            else:
                y = (sample[target] > sample[target].median()).astype(int)
                if y.nunique() < 2 or y.value_counts().min() < 2:
                    st.error("Not enough observations in both target classes for a stratified split.")
                else:
                    X_train,X_test,y_train,y_test = train_test_split(X,y,test_size=0.2,random_state=42,stratify=y)
                    model = make_pipeline(StandardScaler(),LogisticRegression(max_iter=2000))
                    model.fit(X_train,y_train)
                    pred = model.predict(X_test)
                    st.metric("Holdout accuracy",f"{accuracy_score(y_test,pred):.3f}")
                    st.metric("Holdout ROC-AUC",f"{roc_auc_score(y_test,model.predict_proba(X_test)[:,1]):.3f}")
                    coef = pd.DataFrame({"Feature":features,"Coefficient":model[-1].coef_[0]})
                    st.dataframe(coef,use_container_width=True,hide_index=True)
            st.caption("Random splits are not time-ordered validation. Feature importance and coefficients are associations, not causal effects.")
    else:
        st.info("Select at least one predictor.")

else:
    st.title("Data & Sources")
    sources = {
        "Market workbook":mkt,
        "Bank lag workbook — 1 year":lags.get("1yr",pd.DataFrame()),
        "Bank lag workbook — 5 years":lags.get("5yr",pd.DataFrame()),
        "Bank fundamentals — harmonised":banks
    }
    for name,frame in sources.items():
        with st.expander(name):
            a,b,c = st.columns(3)
            a.metric("Rows",len(frame))
            b.metric("Columns",len(frame.columns))
            c.metric("Missing cells",int(frame.isna().sum().sum()))
            report = pd.DataFrame({"Data type":frame.dtypes.astype(str),"Missing":frame.isna().sum(),"Missing %":(frame.isna().mean()*100).round(1)})
            st.dataframe(report,use_container_width=True)
    st.markdown("""
    **Source and interpretation notes**
    - Market data is read from `data_used.xlsx`.
    - Lag data is read from the `1yr` and `5yr` tabs of `Banks_lag_values.xlsx`.
    - Bank fundamentals are read from the four bank tabs of the Bloomberg/annual-report workbook.
    - Union Bank and UCO Bank are reshaped from variable-by-year tables; Bank of Baroda and Central Bank of India are read from annual-record tables.
    - Missing source values are never silently replaced with zero.
    - Different bank disclosures may use different definitions, periods and coverage; review source notes before cross-bank comparisons.
    """)
