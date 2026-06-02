import os
import re
from datetime import datetime
from pathlib import Path

import pandas as pd
import streamlit as st
import yfinance as yf
from openai import OpenAI

APP_NAME = "Blackridge Research AI"
WATCHLIST_FILE = Path("watchlist.csv")

st.set_page_config(page_title=APP_NAME, page_icon="📊", layout="wide")

# ---------- Styling ----------
st.markdown(
    """
    <style>
    .main { background-color: #0f1117; }
    .block-container { padding-top: 2rem; }
    h1, h2, h3, h4 { color: #ffffff; }
    .small-note { color: #a6adbb; font-size: 0.9rem; }
    .brand-card {
        padding: 1.2rem 1.4rem;
        border-radius: 18px;
        background: linear-gradient(135deg, #151827, #24123a);
        border: 1px solid rgba(255,255,255,0.08);
        margin-bottom: 1rem;
    }
    .risk-note {
        padding: 0.9rem 1rem;
        border-radius: 14px;
        background: rgba(255, 193, 7, 0.09);
        border: 1px solid rgba(255, 193, 7, 0.25);
    }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- API setup ----------
def get_openai_client() -> OpenAI:
    api_key = None
    try:
        api_key = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        pass
    api_key = api_key or os.getenv("OPENAI_API_KEY")
    if not api_key:
        st.error("Missing OPENAI_API_KEY. Add it to Streamlit Secrets or your .env/environment variables.")
        st.stop()
    return OpenAI(api_key=api_key)

client = get_openai_client()

# ---------- Helpers ----------
def clean_ticker(ticker: str) -> str:
    return re.sub(r"[^A-Za-z0-9.\-]", "", ticker.upper().strip())

@st.cache_data(ttl=900)
def get_stock_data(ticker: str) -> dict:
    stock = yf.Ticker(ticker)
    info = stock.info or {}
    hist = stock.history(period="1y")

    last_close = None
    one_year_change = None
    if not hist.empty:
        last_close = float(hist["Close"].iloc[-1])
        first_close = float(hist["Close"].iloc[0])
        if first_close:
            one_year_change = (last_close - first_close) / first_close

    return {
        "ticker": ticker,
        "company_name": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "current_price": info.get("currentPrice") or last_close,
        "market_cap": info.get("marketCap"),
        "trailing_pe": info.get("trailingPE"),
        "forward_pe": info.get("forwardPE"),
        "price_to_book": info.get("priceToBook"),
        "revenue_growth": info.get("revenueGrowth"),
        "gross_margins": info.get("grossMargins"),
        "profit_margins": info.get("profitMargins"),
        "return_on_equity": info.get("returnOnEquity"),
        "debt_to_equity": info.get("debtToEquity"),
        "free_cashflow": info.get("freeCashflow"),
        "operating_cashflow": info.get("operatingCashflow"),
        "dividend_yield": info.get("dividendYield"),
        "analyst_rating": info.get("recommendationKey"),
        "one_year_change": one_year_change,
        "business_summary": info.get("longBusinessSummary"),
    }

@st.cache_data(ttl=900)
def get_price_history(ticker: str, period: str = "1y") -> pd.DataFrame:
    hist = yf.Ticker(ticker).history(period=period)
    if hist.empty:
        return pd.DataFrame()
    hist = hist.reset_index()
    return hist[["Date", "Close"]]

def format_number(value):
    if value is None or value == "":
        return "N/A"
    try:
        value = float(value)
    except Exception:
        return str(value)
    abs_value = abs(value)
    if abs_value >= 1_000_000_000_000:
        return f"${value/1_000_000_000_000:.2f}T"
    if abs_value >= 1_000_000_000:
        return f"${value/1_000_000_000:.2f}B"
    if abs_value >= 1_000_000:
        return f"${value/1_000_000:.2f}M"
    return f"{value:,.2f}"

def format_percent(value):
    if value is None:
        return "N/A"
    try:
        return f"{float(value) * 100:.2f}%"
    except Exception:
        return "N/A"

def analyze_stock(data: dict, style: str) -> str:
    prompt = f"""
You are Blackridge Research AI, a stock research assistant for a long-term investor.

Important rules:
- This is general research only, not personalised financial advice.
- Do not say "you should buy" or "you should sell".
- Do not guarantee returns.
- Be practical, balanced, and easy to understand.
- If data is missing, say what is missing and avoid guessing.
- Use a long-term business-owner mindset.

Research style: {style}

Stock data:
{data}

Create a structured stock research report with:

1. Company Overview
2. Business Quality
3. Financial Health
4. Valuation
5. Growth Potential
6. Dividend Profile
7. Key Risks
8. Bull Case
9. Bear Case
10. Research Score out of 10
11. Final View: Interesting / Watchlist / Too Risky
12. What To Monitor Next

Keep it clear and useful for an investor comparing multiple companies.
"""
    response = client.responses.create(
        model="gpt-4.1-mini",
        input=prompt,
    )
    return response.output_text

def ensure_watchlist():
    if not WATCHLIST_FILE.exists():
        pd.DataFrame(columns=["Ticker", "Company", "Score", "View", "Notes", "Last Updated"]).to_csv(WATCHLIST_FILE, index=False)

def load_watchlist() -> pd.DataFrame:
    ensure_watchlist()
    return pd.read_csv(WATCHLIST_FILE)

def save_watchlist(df: pd.DataFrame):
    df.to_csv(WATCHLIST_FILE, index=False)

# ---------- UI ----------
st.markdown(
    f"""
    <div class="brand-card">
        <h1>📊 {APP_NAME}</h1>
        <p class="small-note">AI-powered stock research dashboard for company analysis, valuation review, risk summaries, and watchlist tracking.</p>
    </div>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="risk-note">
    <strong>Research only:</strong> This dashboard is for general stock research and education. It is not personal financial advice and does not place trades.
    </div>
    """,
    unsafe_allow_html=True,
)

with st.sidebar:
    st.header("Settings")
    default_ticker = st.text_input("Ticker", value="AAPL", help="For ASX use .AX, e.g. BHP.AX, CBA.AX")
    period = st.selectbox("Chart period", ["6mo", "1y", "2y", "5y"], index=1)
    research_style = st.selectbox(
        "Research style",
        ["Balanced", "Value investing", "Growth investing", "Dividend investing", "Risk-focused"],
        index=0,
    )
    st.caption("Examples: AAPL, MSFT, NVDA, BHP.AX, CBA.AX, WOW.AX")

main_tab, watchlist_tab, about_tab = st.tabs(["Stock Research", "Watchlist", "About"])

with main_tab:
    ticker = clean_ticker(default_ticker)
    col_a, col_b = st.columns([1, 3])
    with col_a:
        run = st.button("Analyse Stock", type="primary", use_container_width=True)
    with col_b:
        st.write(f"Selected ticker: **{ticker or 'None'}**")

    if run:
        if not ticker:
            st.warning("Enter a ticker first.")
        else:
            with st.spinner("Pulling market data and generating research report..."):
                data = get_stock_data(ticker)
                price_history = get_price_history(ticker, period)
                report = analyze_stock(data, research_style)

            st.subheader(data.get("company_name") or ticker)
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Price", format_number(data.get("current_price")))
            m2.metric("Market Cap", format_number(data.get("market_cap")))
            m3.metric("P/E", data.get("trailing_pe") or "N/A")
            m4.metric("1Y Change", format_percent(data.get("one_year_change")))

            st.subheader("Price Chart")
            if price_history.empty:
                st.info("No price history available for this ticker.")
            else:
                st.line_chart(price_history, x="Date", y="Close", use_container_width=True)

            st.subheader("Key Data")
            display_data = {
                "Sector": data.get("sector"),
                "Industry": data.get("industry"),
                "Forward P/E": data.get("forward_pe"),
                "Price/Book": data.get("price_to_book"),
                "Revenue Growth": format_percent(data.get("revenue_growth")),
                "Profit Margin": format_percent(data.get("profit_margins")),
                "ROE": format_percent(data.get("return_on_equity")),
                "Debt/Equity": data.get("debt_to_equity"),
                "Free Cash Flow": format_number(data.get("free_cashflow")),
                "Dividend Yield": format_percent(data.get("dividend_yield")),
                "Analyst Rating": data.get("analyst_rating"),
            }
            st.dataframe(pd.DataFrame([display_data]), use_container_width=True)

            st.subheader("AI Research Report")
            st.markdown(report)

            st.subheader("Add To Watchlist")
            with st.form("watchlist_form"):
                score = st.text_input("Score", placeholder="e.g. 7.8/10")
                view = st.selectbox("View", ["Interesting", "Watchlist", "Too Risky", "Need More Research"])
                notes = st.text_area("Notes", placeholder="Why this stock is worth monitoring...")
                submitted = st.form_submit_button("Save to Watchlist")
                if submitted:
                    watchlist = load_watchlist()
                    new_row = {
                        "Ticker": ticker,
                        "Company": data.get("company_name") or ticker,
                        "Score": score,
                        "View": view,
                        "Notes": notes,
                        "Last Updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    }
                    watchlist = watchlist[watchlist["Ticker"] != ticker]
                    watchlist = pd.concat([watchlist, pd.DataFrame([new_row])], ignore_index=True)
                    save_watchlist(watchlist)
                    st.success(f"Saved {ticker} to watchlist.")

with watchlist_tab:
    st.subheader("Watchlist")
    watchlist = load_watchlist()
    if watchlist.empty:
        st.info("Your watchlist is empty. Analyse a stock, then save it here.")
    else:
        edited = st.data_editor(watchlist, use_container_width=True, num_rows="dynamic")
        if st.button("Save Watchlist Changes"):
            save_watchlist(edited)
            st.success("Watchlist saved.")
        csv = edited.to_csv(index=False).encode("utf-8")
        st.download_button("Download Watchlist CSV", data=csv, file_name="blackridge_watchlist.csv", mime="text/csv")

with about_tab:
    st.subheader("About This Agent")
    st.write(
        """
        Blackridge Research AI is a research assistant dashboard. It pulls public market data,
        summarises business quality, financial health, valuation, risks, and creates a watchlist view.

        Suggested next upgrades:
        - News sentiment analysis
        - Earnings call transcript summaries
        - ASX value screener
        - Daily email reports
        - Portfolio tracking
        """
    )
