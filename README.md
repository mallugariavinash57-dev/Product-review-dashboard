# Product Review Sentiment Dashboard

## Run the project
1. Install Python 3.10 or newer.
2. Open a terminal in this folder.
3. Install packages:
   `pip install -r requirements.txt`
4. Start the website:
   `streamlit run app.py`
5. Open the local URL printed in the terminal (usually http://localhost:8501).

## CSV format
Required column: `review` (also accepts `review_text`, `text`, `comment`, or `feedback`).
Optional columns: `rating`, `product`, `date`.
See `sample_reviews.csv`.

## Features
- Upload CSV reviews and score each review with VADER or TextBlob.
- Positive / neutral / negative sentiment classification.
- Sentiment pie chart and daily trend chart.
- Frequent words in positive and negative reviews.
- Filter by rating, product, and date.
- Top 10 most negative reviews.
- Optional Gemini grouping into five complaint themes.

## Gemini option
Add a Gemini API key in the sidebar to enable complaint-theme grouping. The app sends up to 150 negative review texts (each shortened to 400 characters) to Gemini only after you click the button. Do not submit confidential customer information.
