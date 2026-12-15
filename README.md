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

**Product:** https://mortgage-iq-rlo0.onrender.com/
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

✏️The `mortgage_rates` table provides the weekly interest rates from FRED for each loan type, while the `loan_types` table provides the loan duration and number of payments. The two tables are joined on `loan_type_id`, and both are needed to calculate the monthly mortgage payment accurately. The `latest` section ensures that the query uses the most recent available interest rates, while the two `?` placeholders pass in the rate change from the slider and the user's loan amount. I checked that the query returns exactly two rows, one for the 15 year loan and one for the 30 year loan.

**The AI step** ([extract_loan_inputs](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L96) and [explain_tradeoff](https://github.com/JME-pixel/mortgage-iq/blob/main/app.py#L275)):

✏️ When a user enters something like "$400k house with 10% down," MortgageIQ sends that sentence to the AI model to identify the home price and down payment and return them in JSON format. The model converts percentages into dollar amounts, and the application calculates the loan amount and uses it as a parameter in the SQL query. If any required information is missing, the application displays a warning instead of guessing. The calculated results are then sent back to the AI model to explain the tradeoffs between mortgage options without recommending one. I chose to use AI instead of traditional input boxes because it allows users to communicate naturally while also helping them understand what the financial results mean.

Inputs I tried whose answer I already knew:

| I typed | It read |
|---|---|
| We're looking at a house around $450,000 and can put 20% down. | $450,000 price, $90,000 down |
| ✏️ $500k house, 10% down | ✏️ |
| ✏️ a house with 20% down | ✏️ |

The explanation said the monthly difference was $687, which matches $3,138 minus $2,451 in the table.

## The verification question

✏️ The AI originally generated code using the `openai/gpt-4o-mini` model, but I noticed that the API key provided through Canvas only supported one specific model. I corrected line 54 of `app.py` to use `deepseek/deepseek-v4.1-flash-1017`. To verify the change, I entered "$450,000 with 20% down," and the AI correctly returned a home price of $450,000 and a down payment of $90,000. The AI also successfully generated an explanation of the mortgage results, confirming that the change worked. See the change in this commit: https://github.com/JME-pixel/mortgage-iq/commit/5e2f68e

## Going further

**Keeping the data up to date.** `db/load_rates.py` downloads both FRED series fresh each time it runs, and `db/build.py` rebuilds the database from the file it saves. Freddie Mac publishes a new rate every Thursday, so running the two scripts and pushing updates the product, and Render rebuilds the database on every deploy.

**Sensitivity analysis.** Two sliders let the user change the rate by up to 2 points either way and change the down payment from 0% to 50%. The app reruns the same SQL join with the new values and shows how the monthly payment and total interest change against the original. ✏️The sliders make it easier to adjust mortgage assumptions and compare monthly payments. When I increased the interest rate by 0.25 percentage points, I noticed that the monthly payments only increased by $62 and $77, but the 30-year loan accumulated nearly 2.5 times more additional interest than the 15-year loan.