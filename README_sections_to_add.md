<!-- Paste everything below under your ## The Plan section in README.md.
     Replace every [bracket]. Sections 5 and 6 are graded on YOUR explanation,
     so the brackets there are questions to answer in your own words. -->

## How to use it

**Product:** [your Render link, for example https://mortgage-iq.onrender.com]
**Walkthrough video:** [add your WebEx link on Thursday]

Type a sentence about the home you want, such as "a $450,000 house with 20% down," and click Compare loans. MortgageIQ shows this week's national average rates for 15 year and 30 year fixed mortgages and what each would cost you per month and in total interest, with a plain English summary of the tradeoff. Sliders below let you see what happens if rates move or you put more or less down. The first visit can take about a minute while the free server wakes up.

## The person who tried it

[Who they are: for example, my mom, who bought a home in (year).]
[What they typed and what they did with it.]
[What they asked, and what I changed after.]

## How I know these numbers are right

The last cell of `app.py` ([link to the cell on GitHub]) recomputes the 30 year loan without SQL. It reads `db/data/mortgage_rates.csv` with polars, takes the latest 30 year rate, computes the monthly payment with the standard amortization formula, then loops through all 360 months, adding each month's interest and reducing the balance. It compares the monthly payment and total interest with what the SQL query returns, and shows "agree" when they match to the cent (payment) and the dollar (interest). The balance after 360 payments comes out to $0.00, which also confirms the payment is right.

[Add a sentence on the result you saw, for example: For a $360,000 loan at X%, Python and SQL both gave $Y per month.]

## Your SQL join and your AI step

**The join** ([link to the cell with COST_SQL]):

```sql
[paste COST_SQL from app.py here]
```

[In your own words: what does each table contribute, why do you need both, and what does the latest CTE do? What do the two ? parameters carry? Mention the row count you checked: the query returns 2 rows, one per loan type.]

**The AI step** ([link to the cells with extract_loan_inputs and explain_tradeoff]):

[In your own words: what goes to the model, what comes back, and how the app uses it. Why does the product need it rather than two number boxes? What inputs did you try whose answer you already knew, and what did it return?]

## The verification question

[Pick one piece of AI output you did not accept as is. What did it give you, what did you change, and how did you know? Link the commit or the cell. If the agent got something right the first time, say what you did to verify it.]

## Going further

**Keeping the data up to date.** `db/load_rates.py` downloads both FRED series fresh each time it runs, and `db/build.py` rebuilds the database from the files it saves. Freddie Mac publishes a new rate every Thursday, so rerunning the two scripts and pushing updates the product. [Say whether you also scheduled it, or what you would need to do that.]

**Sensitivity analysis.** Two sliders let the user change the rate by up to 2 points either way and change the down payment from 0% to 50%. The app reruns the same SQL join with the new values and shows how the monthly payment and total interest change against the original. [Say what you noticed when you tried it.]
