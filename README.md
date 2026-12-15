MortgageIQ.

## The Plan

MortgageIQ is an interactive financial analytics tool designed to help prospective homebuyers compare mortgage options and understand their potential borrowing costs. I plan to have one of my parents, who has experience purchasing a home, test the product and provide feedback on its accuracy, usability, and usefulness in financial decision making.

Users will enter their desired home price and down payment using natural language. The product will display estimated monthly payments, total interest expenses, and total loan repayments for 15 year and 30 year fixed rate mortgages using the latest available weekly national mortgage rates. Users will also see an interactive visualization of historical mortgage rates. These estimates will exclude property taxes, homeowners insurance, private mortgage insurance, and closing costs.

The `mortgage_rates` table will contain real historical mortgage rate data collected through Python from the Federal Reserve Economic Data (FRED) database. The two data series are:

* [MORTGAGE30US](https://fred.stlouisfed.org/series/MORTGAGE30US): Historical weekly mortgage rates beginning April 2, 1971.
* [MORTGAGE15US](https://fred.stlouisfed.org/series/MORTGAGE15US): Historical weekly mortgage rates beginning August 30, 1991.

Both datasets will include observations through the latest available reporting date.

The `loan_types` table will contain a unique loan type identifier, mortgage name, loan term in years, and number of monthly payments. These tables will be joined on the `loan_type_id` column, allowing the product to retrieve the corresponding interest rate and repayment period needed to calculate monthly payments and total borrowing costs.

The AI step will extract the home price and down payment from the user's natural language input and explain the financial tradeoffs between the two mortgage options using the calculated results. Unlike a traditional form, AI allows users to describe their financial circumstances in their own words while receiving a personalized explanation of how each mortgage option affects their monthly expenses and long term borrowing costs.

To go further, I plan to incorporate an interactive sensitivity analysis that demonstrates how changes in interest rates and down payments affect monthly payments and total interest expenses. I also plan to develop a Python script that refreshes the database when new weekly mortgage rates become available.

## How to use it

**Product:** ✏️ [paste your Render link here]
**Walkthrough video:** ✏️ [add your WebEx link on Thursday]

Type a sentence about the home you want, such as "a $450,000 house with 20% down," and click **Compare loans**. MortgageIQ shows this week's national average rates for 15 year and 30 year fixed mortgages, what each would cost you per month and in total interest, and a plain English summary of the tradeoff. Sliders below let you see what happens if rates move or you put more or less down. The first visit can take about a minute while the free server wakes up.

To run it on your own computer: `uv sync`, `uv run python db/build.py`, then `uv run marimo run app.py`, with `OPENROUTER_API_KEY` set in a `.env` file.

## The person who tried it

✏️ [Who they are, for example: my mom, who bought a home in (year).]
✏️ [What they typed and what they did with it.]
✏️ [What they asked, and what I changed after.]

## How I know these numbers are right

The [last cell of `app.py`](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L416) recomputes the 30 year loan without SQL. It reads `db/data/mortgage_rates.csv` with polars, takes the latest 30 year rate, computes the monthly payment with the standard amortization formula, then loops through all 360 months, adding each month's interest and reducing the balance. It compares the monthly payment and the total interest with what the SQL query returns and shows "agree" when they match.

For a $450,000 home with $90,000 down ($360,000 borrowed) at the December 10, 2026 rate of 7.23%, Python and SQL both gave a monthly payment of $2,450.95 and total interest of $522,343.06, and the balance after 360 payments came out to $0.00.

## Your SQL join and your AI step

**The join** ([cell in `app.py`](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L170)):

```sql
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
```

✏️ [In your own words, 3 to 5 sentences: What does `mortgage_rates` give the query, and what does `loan_types` give it? Why do you need both to compute a payment? What does the `latest` part do? What do the two `?` carry? Say that you checked it returns 2 rows, one per loan type.]

**The AI step** ([extract_loan_inputs](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L96) and [explain_tradeoff](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L275)):

✏️ [In your own words: What goes to the model, and what comes back? How does the app use the price and down payment it returns? What does the second call do? Why does the product need this rather than two number boxes?]

Inputs I tried whose answer I already knew:

| I typed | It read |
|---|---|
| We're looking at a house around $450,000 and can put 20% down. | $450,000 price, $90,000 down |
| ✏️ $500k house, 10% down | ✏️ |
| ✏️ a house with 20% down | ✏️ |

The explanation said the monthly difference was $687, which matches $3,138 minus $2,451 in the table.

## The verification question

✏️ [Pick one piece of AI output you did not accept as is. What did it give you, what did you change, and how did you know? Point to the commit or the cell.]

## Going further

**Keeping the data up to date.** `db/load_rates.py` downloads both FRED series fresh each time it runs, and `db/build.py` rebuilds the database from the file it saves. Freddie Mac publishes a new rate every Thursday, so running the two scripts and pushing updates the product, and Render rebuilds the database on every deploy.

**Sensitivity analysis.** Two sliders let the user change the rate by up to 2 points either way and change the down payment from 0% to 50%. The app reruns the same SQL join with the new values and shows how the monthly payment and total interest change against the original. ✏️ [One sentence on what you noticed when you tried it.]
