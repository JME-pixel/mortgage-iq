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

1. Open this folder in a terminal.
2. `uv sync`
3. `uv run marimo run <your-notebook>.py`, with the path to your notebook in place of `<your-notebook>.py`, angle brackets included.
