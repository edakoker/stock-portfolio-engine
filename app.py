"""Presentation layer: the Streamlit web app.

Run with:  streamlit run app.py

This file only shows things and collects input. All rules and calculations live
in validator.py, strategies.py and analysis.py; data comes from data_loader.py.
"""
import pandas as pd
import streamlit as st

from analysis import compare, compute_stats, equal_weight, simulate_decline
from data_loader import DataError, load_data
from models import PROFILES
from strategies import get_strategy
from validator import InputError, validate_input

DISCLAIMER = (
    "Educational tool only. This is not financial advice, nothing here is a "
    "guarantee of future results, and no trades are made. Past performance does "
    "not predict the future."
)
PROFILE_HELP = {
    "Conservative": "Prefers stocks whose prices moved the least over the past year.",
    "Balanced": "Mixes stability and return, with a slight preference for stability.",
    "Growth": "Prefers stocks with high past returns and accepts bigger price swings.",
}


def money(value: float) -> str:
    return "${:,.2f}".format(value)


def pct(value: float, signed: bool = True) -> str:
    return ("{:+.1f}%" if signed else "{:.1f}%").format(value * 100)


@st.cache_data(show_spinner=False)
def load_stats():
    """Read the CSV snapshot once and compute the statistics of all stocks."""
    prices, meta = load_data()
    stats = compute_stats(prices, meta)
    period = (prices.index[0].date(), prices.index[-1].date(), len(prices))
    return stats, period


def run_suggestion(stats, amount, profile):
    """Everything the Suggestion tab shows, computed by the logic layer."""
    portfolio = get_strategy(profile).select(stats, amount)
    by_ticker = {s.ticker: s for s in stats}
    equal = equal_weight([by_ticker[a.ticker] for a in portfolio.allocations], amount)
    return {
        "portfolio": portfolio,
        "equal": equal,
        "comparison": compare(portfolio, equal),
        "scenario": simulate_decline(portfolio, 10.0),
    }


def show_input_form(stats):
    with st.form("input_form"):
        amount_text = st.text_input(
            "Investment amount (USD)", placeholder="for example 10000 or $10,000"
        )
        profile = st.selectbox(
            "Risk profile", PROFILES, index=None, placeholder="Choose a risk profile"
        )
        submitted = st.form_submit_button("Suggest a portfolio", type="primary")
    for name in PROFILES:
        st.caption("**%s:** %s" % (name, PROFILE_HELP[name]))

    if submitted:
        try:
            amount, profile_name = validate_input(amount_text, profile)
            st.session_state["result"] = run_suggestion(stats, amount, profile_name)
            st.session_state.pop("errors", None)
        except InputError as exc:
            st.session_state["errors"] = exc.errors
            st.session_state.pop("result", None)

    for message in st.session_state.get("errors", []):
        st.error(message)


def show_result(result, period):
    portfolio = result["portfolio"]
    equal = result["equal"]
    comparison = result["comparison"]
    scenario = result["scenario"]
    start, end, _ = period

    st.subheader("Suggested portfolio: %s profile" % portfolio.profile)
    col1, col2, col3 = st.columns(3)
    col1.metric("Amount invested", money(portfolio.amount))
    col2.metric("Historical return of this mix", pct(portfolio.portfolio_return))
    col3.metric("Hypothetical value", money(portfolio.final_value))
    st.caption(
        "Hypothetical value = what this exact mix would be worth if you had invested the "
        "amount on %s and held until %s. It is a look back, not a forecast." % (start, end)
    )

    table = pd.DataFrame(
        {
            "Ticker": [a.ticker for a in portfolio.allocations],
            "Company": [a.name for a in portfolio.allocations],
            "Sector": [a.sector for a in portfolio.allocations],
            "Allocation (%)": [a.weight * 100 for a in portfolio.allocations],
            "Amount ($)": [a.amount_usd for a in portfolio.allocations],
        }
    )
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "Allocation (%)": st.column_config.NumberColumn(format="%.0f%%"),
            "Amount ($)": st.column_config.NumberColumn(format="$%.2f"),
        },
    )
    st.caption(
        "Total: 100%% = %s across %d sectors."
        % (money(sum(a.amount_usd for a in portfolio.allocations)),
           len({a.sector for a in portfolio.allocations}))
    )

    st.markdown("**How the %s profile shaped this suggestion**" % portfolio.profile)
    st.write(portfolio.summary)

    st.markdown("**Why each stock was selected**")
    for a in portfolio.allocations:
        with st.expander("%s: %.0f%%, %s" % (a.ticker, a.weight * 100, money(a.amount_usd))):
            st.write(a.reason)

    st.divider()
    st.subheader("Comparison with an equal-weight portfolio")
    st.write(
        "The same four stocks with 25% each, so you can see what the profile weights changed."
    )
    comp_table = pd.DataFrame(
        {
            "Portfolio": ["Suggested (%s)" % portfolio.profile, "Equal-weight"],
            "Historical return (%)": [
                comparison.portfolio_return * 100, comparison.equal_return * 100],
            "Hypothetical value ($)": [
                comparison.portfolio_final_value, comparison.equal_final_value],
        }
    )
    st.dataframe(
        comp_table,
        hide_index=True,
        width="stretch",
        column_config={
            "Historical return (%)": st.column_config.NumberColumn(format="%+.1f%%"),
            "Hypothetical value ($)": st.column_config.NumberColumn(format="$%.2f"),
        },
    )
    st.bar_chart(comp_table.set_index("Portfolio")[["Historical return (%)"]])
    if comparison.better == "suggested":
        verdict = "The suggested mix ended %s higher (%s points)." % (
            money(comparison.value_difference), "{:+.1f}".format(comparison.return_difference * 100))
    elif comparison.better == "equal-weight":
        verdict = "The equal-weight mix ended %s higher (%s points for the suggested mix)." % (
            money(-comparison.value_difference), "{:+.1f}".format(comparison.return_difference * 100))
    else:
        verdict = "Both mixes ended with the same value."
    st.write(verdict + " This only describes the past year; it does not mean one mix is better in general.")

    st.divider()
    st.subheader("Scenario: all four stocks fall 10%")
    col1, col2 = st.columns(2)
    col1.metric("Loss", money(scenario.loss))
    col2.metric("Remaining value", money(scenario.remaining_value))
    st.caption(
        "The four weights add up to 100%, so a 10% fall in every stock is always a 10% loss "
        "of the amount invested, whichever profile you choose. This is a what-if, not a prediction."
    )


def show_all_stocks(stats, period):
    start, end, days = period
    st.subheader("All %d stocks in the data set" % len(stats))
    st.write(
        "Statistics used by every strategy. Period: %s to %s (%d trading days)." % (start, end, days)
    )
    table = pd.DataFrame(
        {
            "Ticker": [s.ticker for s in stats],
            "Company": [s.name for s in stats],
            "Sector": [s.sector for s in stats],
            "1-year return (%)": [s.historical_return * 100 for s in stats],
            "Volatility (% per year)": [s.volatility * 100 for s in stats],
        }
    ).sort_values("1-year return (%)", ascending=False)
    st.dataframe(
        table,
        hide_index=True,
        width="stretch",
        column_config={
            "1-year return (%)": st.column_config.NumberColumn(format="%+.1f%%"),
            "Volatility (% per year)": st.column_config.NumberColumn(format="%.1f%%"),
        },
    )


def show_about(period):
    start, end, days = period
    st.subheader("How it works")
    st.markdown(
        """
1. **Data.** About one year of daily adjusted closing prices for 20 well-known US stocks
   in 5 sectors (%s to %s, %d trading days), downloaded once from Yahoo Finance and stored as CSV.
   The app never contacts Yahoo while running.
2. **Statistics.** Historical return = (last price - first price) / first price.
   Volatility = standard deviation of daily returns x square root of 252.
3. **Scoring.** Each risk profile scores every stock from its return and volatility
   (each compared with all 20 stocks): Conservative 0.7 x low volatility + 0.3 x return,
   Balanced 0.6 x low volatility + 0.4 x return, Growth 0.3 x low volatility + 0.7 x return.
4. **Selection.** The best stock of each of the three best sectors, plus the best remaining stock.
   So every suggestion has 4 stocks from at least 3 sectors.
5. **Allocation.** Fixed weights by rank: Conservative 30/30/20/20, Balanced 35/25/20/20,
   Growth 40/30/20/10 (percent, best score first). Dollar amounts add up to exactly your amount.
"""
        % (start, end, days)
    )
    st.subheader("Limitations")
    st.markdown(
        """
- The suggestion only looks at **one year of the past**. A different year would give different stocks.
- Only 20 stocks are considered, and only price data (adjusted for splits and dividends), not company news or valuation.
- Volatility is a simple measure of price swings, not a complete measure of risk.
- The weights and score formulas are our own simple design choices, not an investment theory.
- Hypothetical values assume no fees, no taxes and no trading costs.
"""
    )
    st.info(DISCLAIMER)


def main():
    st.set_page_config(page_title="Stock Portfolio Suggestion Engine", page_icon="📈", layout="wide")
    st.title("Stock Portfolio Suggestion Engine")
    st.warning(DISCLAIMER)

    try:
        stats, period = load_stats()
    except DataError as exc:
        st.error(str(exc))
        st.stop()

    tab_suggest, tab_stocks, tab_about = st.tabs(
        ["Suggestion", "Stock analysis", "About and limitations"]
    )
    with tab_suggest:
        show_input_form(stats)
        if "result" in st.session_state:
            show_result(st.session_state["result"], period)
    with tab_stocks:
        show_all_stocks(stats, period)
    with tab_about:
        show_about(period)


main()