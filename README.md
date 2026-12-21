# Indian Banking & Markets Analytics — Streamlit

A multi-page Streamlit application built from the three supplied Excel workbooks.

## Features
- Market and macro time-series explorer with indexed performance and correlation.
- Bank of Baroda, Central Bank of India, UCO Bank and Union Bank lag analysis (1-year and 5-year source tabs).
- Annual bank fundamentals explorer.
- Exploratory regression/classification model lab.
- Data completeness and source caveats page.
- CSV downloads from the filtered views.

## Project structure
```text
fin_app_streamlit/
├── streamlit_app.py
├── app_pages/
│   ├── overview.py
│   ├── market.py
│   ├── lag_analysis.py
│   ├── banking.py
│   ├── model_lab.py
│   └── data_quality.py
├── utils/
│   ├── __init__.py
│   ├── data.py
│   └── charts.py
├── data/
│   ├── data_used.xlsx
│   ├── Banks_lag_values.xlsx
│   └── bank_fundamentals.xlsx
├── .streamlit/config.toml
├── requirements.txt
├── tests/
└── README.md
```

## Run locally
Python 3.10+ is recommended.

```bash
python -m venv .venv
# Windows:
.venv\\Scripts\\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run streamlit_app.py
```

## Deploy on Streamlit Community Cloud
1. Create a GitHub repository and upload the complete contents of this project.
2. Open https://share.streamlit.io/ and sign in with GitHub.
3. Select **New app**.
4. Choose your repository and branch.
5. Set **Main file path** to `streamlit_app.py`.
6. Click **Deploy**.

Keep the three Excel workbooks in the `data/` directory in the deployed repository. If the repository is public, anyone can download those source files; remove or anonymise sensitive data before publishing.

## Data notes
- `data_used.xlsx`: daily market and macroeconomic data.
- `Banks_lag_values.xlsx`: 1-year and 5-year lag datasets for four banks.
- `bank_fundamentals.xlsx`: original bank fundamentals workbook, including sheets for Bank of Baroda, Union Bank, Central Bank of India and UCO Bank.
- Missing source values are not converted to zero.
- Annual fundamentals are not guaranteed to be perfectly comparable across banks because the source sheets have different layouts, definitions and disclosure coverage.

## Model Lab cautions
The model lab uses selected complete cases and a random holdout split. For time-series forecasting, replace this with time-ordered validation before relying on results. Feature importance and coefficients indicate model association, not causation.
