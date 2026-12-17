import marimo

__generated_with = "0.26.1"
app = marimo.App(width="medium", sql_output="polars", app_title="MortgageIQ")


@app.cell
def _():
    import json
    import os
    from functools import cache

    import altair as alt
    import duckdb
    import marimo as mo
    import polars as pl
    import requests
    return alt, cache, duckdb, json, mo, os, pl, requests


@app.cell
def _(mo):
    mo.md("""
    # MortgageIQ

    **Should you take a 15 year or a 30 year mortgage?** Describe the home you
    want to buy in your own words. MortgageIQ reads your price and down payment,
    looks up this week's national average rates, and shows what each loan
    would cost you every month and over its whole life.
    """)
    return


@app.cell
def _(duckdb, mo, pl):
    DB_PATH = mo.notebook_dir() / "db" / "database.duckdb"
    con = duckdb.connect(str(DB_PATH), read_only=True)


    def run_query(sql, params):
        """Run a SQL query with ? parameters and return the rows as a polars table."""
        cursor = con.cursor()
        result = cursor.execute(sql, params)
        columns = [column[0] for column in result.description]
        rows = result.fetchall()
        cursor.close()
        return pl.DataFrame(rows, schema=columns, orient="row")
    return (run_query,)


@app.cell
def _(mo, os, requests):
    OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"
    MODEL = "deepseek/deepseek-v4.1-flash-1017"  # the only model the class key allows


    def load_env_file(path):
        """On your computer, read OPENROUTER_API_KEY from .env. On Render it comes from the settings."""
        if path.exists():
            for line in path.read_text().splitlines():
                if "=" in line and not line.strip().startswith("#"):
                    key, value = line.split("=", 1)
                    os.environ.setdefault(key.strip(), value.strip().strip('"'))


    load_env_file(mo.notebook_dir() / ".env")
    API_KEY = os.environ.get("OPENROUTER_API_KEY", "")


    def ask_model(messages):
        """Send messages to the model through OpenRouter and return its reply text."""
        body = {"model": MODEL, "messages": messages, "temperature": 0}
        response = requests.post(
            OPENROUTER_URL,
            headers={"Authorization": f"Bearer {API_KEY}"},
            json=body,
            timeout=60,
        )
        response.raise_for_status()
        return response.json()["choices"][0]["message"]["content"]
    return API_KEY, ask_model


@app.cell
def _(ask_model, cache, json):
    EXTRACT_PROMPT = """You read a home buyer's sentence and pull out two numbers.
    Return JSON only, in this form: {"home_price": number or null, "down_payment": number or null}
    Rules:
    - Both values are in US dollars, as plain numbers with no commas or symbols.
    - "450k" means 450000. "1.2 million" means 1200000.
    - If the down payment is a percent, convert it to dollars using the home price.
    - If a value is not in the sentence, use null. Do not guess."""


    @cache
    def extract_loan_inputs(sentence):
        """AI step 1: turn the user's sentence into a home price and a down payment."""
        reply = ask_model(
            [
                {"role": "system", "content": EXTRACT_PROMPT},
                {"role": "user", "content": sentence},
            ]
        )
        # Keep only the JSON object, in case the model wraps it in other text
        values = json.loads(reply[reply.index("{") : reply.rindex("}") + 1])
        home_price = values.get("home_price")
        down_payment = values.get("down_payment")
        return {
            "home_price": float(home_price) if home_price is not None else None,
            "down_payment": float(down_payment) if down_payment is not None else None,
        }
    return (extract_loan_inputs,)


@app.cell
def _(mo):
    EXAMPLE = "We're looking at a house around $450,000 and can put 20% down."
    form = mo.ui.text_area(
        value=EXAMPLE,
        placeholder="Example: a $600k condo with $90,000 down",
        full_width=True,
        rows=2,
    ).form(submit_button_label="Compare loans")
    form
    return EXAMPLE, form


@app.cell
def _(API_KEY, EXAMPLE, extract_loan_inputs, form, mo):
    mo.stop(
        not API_KEY,
        mo.callout(mo.md("The AI step needs `OPENROUTER_API_KEY` to be set."), kind="danger"),
    )
    sentence = form.value or EXAMPLE

    try:
        loan_inputs = extract_loan_inputs(sentence)
        problem = None
    except Exception as error:
        loan_inputs = None
        problem = f"The model could not read that sentence ({error}). Try again."

    if problem is None:
        if loan_inputs["home_price"] is None or loan_inputs["home_price"] <= 0:
            problem = "I couldn't find a home price. Try something like: a $400,000 house."
        elif loan_inputs["down_payment"] is None:
            problem = "I couldn't find a down payment. Try adding: with $50,000 down, or 10% down."
        elif not 0 <= loan_inputs["down_payment"] < loan_inputs["home_price"]:
            problem = "The down payment has to be less than the home price."

    mo.stop(problem is not None, mo.callout(mo.md((problem or "").replace("$", "\\$")), kind="warn"))

    home_price = loan_inputs["home_price"]
    down_payment = loan_inputs["down_payment"]
    loan_amount = home_price - down_payment

    mo.md(
        f"**Read from your sentence:** home price **\\${home_price:,.0f}**, "
        f"down payment **\\${down_payment:,.0f}** ({down_payment / home_price:.0%}), "
        f"so you would borrow **\\${loan_amount:,.0f}**."
    )
    return down_payment, home_price, loan_amount


@app.cell
def _(run_query):
    # The join: each loan type's latest weekly rate (mortgage_rates, real FRED data)
    # with its term and number of payments (loan_types). The user's loan amount and
    # an optional rate change come in as ? parameters.
    COST_SQL = """
    WITH latest AS (
        SELECT loan_type_id, MAX(week_date) AS week_date
        FROM mortgage_rates
        GROUP BY loan_type_id
    ),
    rates AS (
        SELECT
            lt.loan_name,
            lt.term_years,
            lt.num_payments,
            r.week_date            AS rate_week,
            r.rate_pct + ?         AS rate_pct,
            CAST(? AS DOUBLE)      AS loan_amount
        FROM mortgage_rates AS r
        JOIN latest
          ON latest.loan_type_id = r.loan_type_id
         AND latest.week_date    = r.week_date
        JOIN loan_types AS lt
          ON lt.loan_type_id = r.loan_type_id
    ),
    payments AS (
        SELECT
            *,
            loan_amount * (rate_pct / 1200)
                / (1 - POWER(1 + rate_pct / 1200, -num_payments)) AS monthly_payment
        FROM rates
    )
    SELECT
        loan_name,
        term_years,
        rate_week,
        rate_pct,
        monthly_payment,
        monthly_payment * num_payments                AS total_paid,
        monthly_payment * num_payments - loan_amount  AS total_interest
    FROM payments
    ORDER BY term_years
    """


    def cost_by_loan_type(loan_amount, rate_change=0.0):
        """Monthly payment, total paid and total interest for each loan type."""
        return run_query(COST_SQL, [rate_change, loan_amount])
    return (cost_by_loan_type,)


@app.cell
def _(cost_by_loan_type, loan_amount):
    costs = cost_by_loan_type(loan_amount)
    return (costs,)


@app.cell
def _(alt, costs, mo, pl):
    rate_week = costs["rate_week"][0]

    table = costs.select(
        pl.col("loan_name").alias("Loan"),
        pl.col("rate_pct").map_elements(lambda v: f"{v:.2f}%", return_dtype=pl.String).alias("Rate"),
        pl.col("monthly_payment").map_elements(lambda v: f"${v:,.0f}", return_dtype=pl.String).alias("Monthly payment"),
        pl.col("total_interest").map_elements(lambda v: f"${v:,.0f}", return_dtype=pl.String).alias("Total interest"),
        pl.col("total_paid").map_elements(lambda v: f"${v:,.0f}", return_dtype=pl.String).alias("Total paid"),
    )

    long = costs.unpivot(
        index="loan_name",
        on=["monthly_payment", "total_interest"],
        variable_name="measure",
        value_name="dollars",
    ).with_columns(
        pl.col("measure").replace({"monthly_payment": "Monthly payment", "total_interest": "Total interest"})
    )
    bars = (
        alt.Chart(long)
        .mark_bar()
        .encode(
            x=alt.X("loan_name:N", title=None),
            y=alt.Y("dollars:Q", title="Dollars", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("loan_name:N", legend=None),
            column=alt.Column("measure:N", title=None),
            tooltip=[
                alt.Tooltip("loan_name:N", title="Loan"),
                alt.Tooltip("dollars:Q", title="Dollars", format="$,.0f"),
            ],
        )
        .resolve_scale(y="independent")
        .properties(width=160, height=220)
    )

    mo.vstack(
        [
            mo.md(f"### What each loan would cost you (rates for the week of {rate_week:%B} {rate_week.day}, {rate_week.year})"),
            mo.hstack([mo.ui.table(table, selection=None, pagination=False), bars], widths=[1, 1]),
            mo.md(
                "_Principal and interest only. Taxes, insurance, PMI and closing costs are not included._"
            ),
        ]
    )
    return


@app.cell
def _(ask_model, cache, costs, down_payment, home_price, mo):
    @cache
    def explain_tradeoff(home_price, down_payment, summary):
        """AI step 2: explain the 15 vs 30 year tradeoff in plain English."""
        prompt = (
            f"A home buyer is looking at a ${home_price:,.0f} home with ${down_payment:,.0f} down.\n"
            f"Here are the computed results:\n{summary}\n\n"
            "In two or three short sentences, explain the tradeoff between the two loans "
            "for this buyer, using these exact numbers. Mention the difference in monthly "
            "payment and the difference in total interest. Do not tell them which to choose, "
            "do not add any numbers that are not given, and do not use dashes."
        )
        return ask_model([{"role": "user", "content": prompt}])


    summary = "\n".join(
        f"{row['loan_name']}: rate {row['rate_pct']:.2f}%, monthly payment ${row['monthly_payment']:,.0f}, "
        f"total interest ${row['total_interest']:,.0f}"
        for row in costs.iter_rows(named=True)
    )

    try:
        explanation = explain_tradeoff(home_price, down_payment, summary)
    except Exception:
        explanation = "The explanation is not available right now. The numbers above are still correct."

    mo.callout(mo.md("**In plain English:** " + explanation.replace("$", "\\$")), kind="info")
    return


@app.cell
def _(mo):
    mo.md("""
    ## What if rates or your down payment change?
    """)
    return


@app.cell
def _(down_payment, home_price, mo):
    rate_change = mo.ui.slider(
        start=-2.0, stop=2.0, step=0.25, value=0.0, label="Change in rate (percentage points)", show_value=True
    )
    down_pct = mo.ui.slider(
        start=0, stop=50, step=5,
        value=min(50, round(down_payment / home_price * 100 / 5) * 5),
        label="Down payment (% of price)", show_value=True,
    )
    mo.vstack([rate_change, down_pct])
    return down_pct, rate_change


@app.cell
def _(cost_by_loan_type, costs, down_pct, home_price, mo, pl, rate_change):
    new_loan = home_price * (1 - down_pct.value / 100)
    what_if = cost_by_loan_type(new_loan, rate_change.value).join(
        costs.select("loan_name", pl.col("monthly_payment").alias("base_monthly"),
                     pl.col("total_interest").alias("base_interest")),
        on="loan_name",
    )
    lines = [
        f"| Loan | Rate | Monthly payment | Change | Total interest | Change |",
        f"|---|---|---|---|---|---|",
    ]
    for row in what_if.iter_rows(named=True):
        lines.append(
            f"| {row['loan_name']} | {row['rate_pct']:.2f}% | \\${row['monthly_payment']:,.0f} "
            f"| {row['monthly_payment'] - row['base_monthly']:+,.0f} "
            f"| \\${row['total_interest']:,.0f} | {row['total_interest'] - row['base_interest']:+,.0f} |"
        )
    mo.vstack([mo.md(f"Borrowing **\\${new_loan:,.0f}**"), mo.md("\n".join(lines))])
    return


@app.cell
def _(mo):
    mo.md("""
    ## Rate time machine: what would this loan have cost in another year?

    Pick a year to see what the same loan would cost at that year's average rate.
    """)
    return


@app.cell
def _(mo):
    machine_year = mo.ui.dropdown(
        options=[str(year) for year in range(1971, 2027)], value="2021", label="Buy in"
    )
    machine_year
    return (machine_year,)


@app.cell
def _(loan_amount, run_query):
    # A second join: average rate for every year (mortgage_rates, real FRED data)
    # with each loan's number of payments (loan_types), for the user's loan amount.
    YEARLY_SQL = """
    WITH yearly AS (
        SELECT loan_type_id, YEAR(week_date) AS rate_year, AVG(rate_pct) AS avg_rate
        FROM mortgage_rates
        GROUP BY loan_type_id, YEAR(week_date)
    )
    SELECT
        lt.loan_name,
        lt.term_years,
        y.rate_year,
        y.avg_rate,
        CAST(? AS DOUBLE) * (y.avg_rate / 1200)
            / (1 - POWER(1 + y.avg_rate / 1200, -lt.num_payments)) AS monthly_payment
    FROM yearly AS y
    JOIN loan_types AS lt
      ON lt.loan_type_id = y.loan_type_id
    ORDER BY y.rate_year, lt.term_years
    """
    payment_by_year = run_query(YEARLY_SQL, [loan_amount])
    return (payment_by_year,)


@app.cell
def _(alt, costs, loan_amount, machine_year, mo, payment_by_year, pl, run_query):
    year = int(machine_year.value)
    today_30 = costs.filter(pl.col("term_years") == 30).row(0, named=True)
    then_30 = payment_by_year.filter(
        (pl.col("term_years") == 30) & (pl.col("rate_year") == year)
    ).row(0, named=True)

    monthly_gap = then_30["monthly_payment"] - today_30["monthly_payment"]
    lifetime_gap = monthly_gap * 360
    direction = "less" if monthly_gap < 0 else "more"

    share_higher = run_query(
        "SELECT AVG(CASE WHEN rate_pct > ? THEN 1.0 ELSE 0.0 END) AS share "
        "FROM mortgage_rates WHERE loan_type_id = 1",
        [today_30["rate_pct"]],
    )["share"][0]

    story = (
        f"In **{year}**, the average 30 year rate was **{then_30['avg_rate']:.2f}%**, so this "
        f"\\${loan_amount:,.0f} loan would cost **\\${then_30['monthly_payment']:,.0f} a month**. "
        f"That is **\\${abs(monthly_gap):,.0f} {direction}** than today's "
        f"\\${today_30['monthly_payment']:,.0f}, or about **\\${abs(lifetime_gap):,.0f} {direction}** "
        f"over 30 years. Since 1971, the 30 year rate has been higher than today's "
        f"{today_30['rate_pct']:.2f}% in **{share_higher:.0%} of weeks**."
    )

    payment_line = (
        alt.Chart(payment_by_year)
        .mark_line(point=True)
        .encode(
            x=alt.X("rate_year:O", title=None, axis=alt.Axis(values=list(range(1975, 2027, 5)))),
            y=alt.Y("monthly_payment:Q", title="Monthly payment", axis=alt.Axis(format="$,.0f")),
            color=alt.Color("loan_name:N", title="Loan"),
            tooltip=[
                alt.Tooltip("rate_year:O", title="Year"),
                alt.Tooltip("loan_name:N", title="Loan"),
                alt.Tooltip("avg_rate:Q", title="Average rate", format=".2f"),
                alt.Tooltip("monthly_payment:Q", title="Monthly payment", format="$,.0f"),
            ],
        )
    )
    year_marker = (
        alt.Chart(pl.DataFrame({"rate_year": [year]}))
        .mark_rule(color="gray", strokeDash=[4, 4])
        .encode(x="rate_year:O")
    )
    mo.vstack(
        [
            mo.callout(mo.md(story), kind="info"),
            (payment_line + year_marker).properties(width="container", height=280),
            mo.md("_The 15 year series starts in 1991, so its line begins there._"),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## How mortgage rates have moved
    """)
    return


@app.cell
def _(mo):
    start_year = mo.ui.dropdown(
        options=[str(year) for year in range(1971, 2027)], value="2000", label="Show rates since"
    )
    start_year
    return (start_year,)


@app.cell
def _(alt, mo, run_query, start_year):
    history = run_query(
        """
        SELECT r.week_date, lt.loan_name, r.rate_pct
        FROM mortgage_rates AS r
        JOIN loan_types AS lt ON lt.loan_type_id = r.loan_type_id
        WHERE YEAR(r.week_date) >= ?
        ORDER BY r.week_date
        """,
        [int(start_year.value)],
    )

    line = (
        alt.Chart(history)
        .mark_line()
        .encode(
            x=alt.X("week_date:T", title=None),
            y=alt.Y("rate_pct:Q", title="Average rate (%)", scale=alt.Scale(zero=False)),
            color=alt.Color("loan_name:N", title="Loan"),
            tooltip=[
                alt.Tooltip("week_date:T", title="Week"),
                alt.Tooltip("loan_name:N", title="Loan"),
                alt.Tooltip("rate_pct:Q", title="Rate", format=".2f"),
            ],
        )
        .properties(width="container", height=280)
    )
    mo.vstack(
        [
            line,
            mo.md(
                "_Source: Freddie Mac Primary Mortgage Market Survey, via FRED, Federal Reserve Bank of St. Louis: "
                "[MORTGAGE30US](https://fred.stlouisfed.org/series/MORTGAGE30US) and "
                "[MORTGAGE15US](https://fred.stlouisfed.org/series/MORTGAGE15US). "
                "The 15 year series starts in 1991._"
            ),
        ]
    )
    return


@app.cell
def _(mo):
    mo.md("""
    ## How I know these numbers are right
    """)
    return


@app.cell
def _(costs, loan_amount, mo, pl):
    # Recompute the 30 year loan in Python straight from the CSV file the database
    # was built from, with a month by month loop, and compare it with the SQL result.
    rates_file = pl.read_csv(mo.notebook_dir() / "db" / "data" / "mortgage_rates.csv", try_parse_dates=True)
    thirty = rates_file.filter(pl.col("loan_type_id") == 1).sort("week_date")
    check_rate = thirty["rate_pct"][-1]

    monthly_rate = check_rate / 100 / 12
    check_payment = loan_amount * monthly_rate / (1 - (1 + monthly_rate) ** -360)

    balance = loan_amount
    check_interest = 0.0
    for month in range(360):
        interest = balance * monthly_rate
        check_interest += interest
        balance -= check_payment - interest

    sql_row = costs.filter(pl.col("term_years") == 30).row(0, named=True)
    payment_agrees = abs(check_payment - sql_row["monthly_payment"]) < 0.01
    interest_agrees = abs(check_interest - sql_row["total_interest"]) < 1.00

    mo.callout(
        mo.md(
            f"30 year loan, rate {check_rate:.2f}%.\n\n"
            f"Monthly payment: Python **\\${check_payment:,.2f}**, SQL **\\${sql_row['monthly_payment']:,.2f}**: "
            f"{'agree' if payment_agrees else 'DO NOT agree'}.\n\n"
            f"Total interest (360 month loop): Python **\\${check_interest:,.2f}**, "
            f"SQL **\\${sql_row['total_interest']:,.2f}**: {'agree' if interest_agrees else 'DO NOT agree'}.\n\n"
            f"Final balance after 360 payments: \\${abs(balance):,.2f}"
        ),
        kind="success" if payment_agrees and interest_agrees else "danger",
    )
    return


if __name__ == "__main__":
    app.run()
