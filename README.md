# Blackridge Research AI

A Streamlit dashboard for AI-assisted stock research.

## Features

- Enter US or ASX stock tickers
- Pull market data via `yfinance`
- Generate AI research reports with OpenAI
- View price chart
- Save stocks to a watchlist
- Export watchlist as CSV

## Important

This is a research and education tool only. It is not personal financial advice and does not place trades.

## Local Setup

1. Install dependencies:

```bash
pip install -r requirements.txt
```

2. Add your OpenAI API key.

Create a `.env` file:

```bash
OPENAI_API_KEY=your_openai_api_key_here
```

3. Run the dashboard:

```bash
streamlit run dashboard.py
```

## Streamlit Cloud Deployment

1. Create a GitHub repository.
2. Upload these files.
3. Go to Streamlit Community Cloud.
4. Connect your repo.
5. Add your secret:

```toml
OPENAI_API_KEY="your_openai_api_key_here"
```

6. Deploy.

## Example tickers

US:

- AAPL
- MSFT
- NVDA
- AMZN

ASX:

- BHP.AX
- CBA.AX
- WOW.AX
- CSL.AX
