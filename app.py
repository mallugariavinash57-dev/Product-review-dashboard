
import os
import re
from collections import Counter

import pandas as pd
import streamlit as st
import plotly.express as px
from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
from textblob import TextBlob

st.set_page_config(page_title="Product Review Sentiment Dashboard", page_icon="📊", layout="wide")

st.title("📊 Product Review Sentiment Dashboard")
st.caption("Understand what customers feel from hundreds of product reviews.")

REQUIRED_COLUMNS = {"review"}
ALIASES = {
    "review": ["review", "review_text", "text", "comment", "feedback"],
    "rating": ["rating", "stars", "score"],
    "product": ["product", "product_name", "item"],
    "date": ["date", "review_date", "created_at", "timestamp"],
}

def normalize_columns(df):
    df = df.copy()
    df.columns = [str(c).strip().lower().replace(" ", "_") for c in df.columns]
    rename = {}
    for target, choices in ALIASES.items():
        for col in choices:
            if col in df.columns:
                rename[col] = target
                break
    return df.rename(columns=rename)

def sentiment_score(text, method, vader):
    text = str(text)
    if method == "VADER":
        compound = vader.polarity_scores(text)["compound"]
        label = "Positive" if compound >= 0.05 else "Negative" if compound <= -0.05 else "Neutral"
        return compound, label
    polarity = TextBlob(text).sentiment.polarity
    label = "Positive" if polarity > 0.1 else "Negative" if polarity < -0.1 else "Neutral"
    return polarity, label

def common_words(series, limit=12):
    stop = set("""
        the a an and or but if is are was were be been being to of in on for with
        this that it its i we they you he she my our your their as at from by not
        have has had do does did so very just product one get got can could would
        will really more than when what which who about after before all
    """.split())
    words = []
    for value in series.dropna().astype(str):
        words.extend(re.findall(r"[a-zA-Z]{3,}", value.lower()))
    counts = Counter(w for w in words if w not in stop)
    return pd.DataFrame(counts.most_common(limit), columns=["word", "count"])

def gemini_themes(complaints, api_key):
    try:
        from google import genai
        client = genai.Client(api_key=api_key)
        sample = "\n".join(f"- {x[:400]}" for x in complaints[:150])
        prompt = f"""Analyze these negative product reviews. Group the complaints into exactly 5 concise themes.
Return only valid JSON as an array of objects with keys theme and count. Counts should estimate how many
reviews fit each theme, and the five counts should add up to {len(complaints)} if possible.
Reviews:
{sample}"""
        response = client.models.generate_content(
            model="gemini-2.0-flash",
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )
        data = json.loads(response.text)
        return pd.DataFrame(data)
    except Exception as exc:
        st.error(f"Gemini analysis could not be completed: {exc}")
        return pd.DataFrame()

with st.sidebar:
    st.header("⚙️ Analysis settings")
    method = st.radio("Sentiment method", ["VADER", "TextBlob"], help="VADER is usually a good choice for short review text.")
    st.markdown("---")
    st.subheader("Optional: Gemini complaint themes")
    gemini_key = st.text_input("Gemini API key", type="password", help="Only used when you click the theme analysis button.")

uploaded = st.file_uploader("Upload a reviews CSV file", type=["csv"])
if uploaded is None:
    st.info("Upload a CSV to begin. Required column: **review** (also accepts review_text, text, comment or feedback). Optional columns: rating, product and date.")
    demo = pd.DataFrame({
        "date": ["2026-01-03","2026-01-05","2026-01-08","2026-01-10","2026-01-12","2026-01-15","2026-01-18","2026-01-20","2026-01-22","2026-01-25","2026-01-27","2026-01-30"],
        "product": ["Phone A","Phone A","Phone B","Phone A","Phone B","Phone A","Phone B","Phone A","Phone B","Phone A","Phone B","Phone A"],
        "rating": [5,1,4,2,5,1,3,2,5,1,4,2],
        "review": [
            "Excellent battery life and a bright screen. Very happy.",
            "Battery drains quickly and the phone gets hot. Very disappointed.",
            "Good camera and smooth performance.",
            "The screen cracked easily and customer support was unhelpful.",
            "Great value, fast delivery and easy setup.",
            "Terrible battery and poor build quality. It stopped working.",
            "Average product, nothing special but it works.",
            "Slow performance and frustrating software updates.",
            "Amazing camera quality. I love this phone.",
            "Very bad sound quality and the battery is awful.",
            "Decent phone for the price.",
            "The charging port broke and service was slow."
        ]         
    })
    st.download_button("⬇️ Download sample CSV", demo.to_csv(index=False).encode("utf-8"), "sample_reviews.csv", "text/csv")
    st.stop()

try:  
    raw = pd.read_csv(uploaded)
except Exception as exc:
    st.error(f"Could not read this CSV: {exc}")
    st.stop()

df = normalize_columns(raw)HB
if "review" not in df.columns:
    st.error("A review text column is required. Name it review, review_text, text, comment or feedback.")
    st.stop()

df["review"] = df["review"].fillna("").astype(str).str.strip()
df = df[df["review"] != ""].copy()
if df.empty:
    st.warning("No non-empty reviews were found in the CSV.")
    st.stop()

if "rating" not in df.columns:
    df["rating"] = pd.NA
else:
    df["rating"] = pd.to_numeric(df["rating"], errors="coerce")
if "product" not in df.columns: 
    df["product"] = "Unspecified"
df["product"] = df["product"].fillna("Unspecified").astype(str)
if "date" not in df.columns:  
    df["date"] = pd.NaT
else:
    df["date"] = pd.to_datetime(df["date"], errors="coerce")

vader = SentimentIntensityAnalyzer()
scores = df["review"].apply(lambda x: sentiment_score(x, method, vader))
df["sentiment_score"] = scores.apply(lambda x: x[0])
df["sentiment"] = scores.apply(lambda x: x[1])

st.success(f"Loaded and analyzed {len(df):,} reviews using {method}.")

with st.sidebar:
    st.header("🔎 Filters")
    ratings = sorted(df["rating"].dropna().unique().tolist())
    selected_ratings = st.multiselect("Rating", ratings, default=ratings)
    products = sorted(df["product"].unique().tolist())
    selected_products = st.multiselect("Product", products, default=products)
    valid_dates = df["date"].dropna()
    if not valid_dates.empty:
        start_date, end_date = st.date_input("Date range", value=(valid_dates.min().date(), valid_dates.max().date()))
    else:
        start_date = end_date = None

filtered = df[df["product"].isin(selected_products)].copy()
if ratings:
    filtered = filtered[filtered["rating"].isna() | filtered["rating"].isin(selected_ratings)]
if start_date is not None and end_date is not None:
    filtered = filtered[filtered["date"].isna() | ((filtered["date"].dt.date >= start_date) & (filtered["date"].dt.date <= end_date))]

if filtered.empty:
    st.warning("No reviews match the selected filters.")
    st.stop()

positive = int((filtered["sentiment"] == "Positive").sum())
neutral = int((filtered["sentiment"] == "Neutral").sum())
negative = int((filtered["sentiment"] == "Negative").sum())
avg_rating = filtered["rating"].mean()

m1, m2, m3, m4 = st.columns(4)
m1.metric("Total reviews", f"{len(filtered):,}")
m2.metric("Positive", f"{positive:,}")
m3.metric("Negative", f"{negative:,}")
m4.metric("Average rating", "N/A" if pd.isna(avg_rating) else f"{avg_rating:.2f} / 5")

left, right = st.columns(2)
with left:
    st.subheader("Sentiment distribution")
    pie_data = pd.DataFrame({"Sentiment": ["Positive", "Neutral", "Negative"], "Reviews": [positive, neutral, negative]})
    fig = px.pie(pie_data, names="Sentiment", values="Reviews", hole=0.35, color="Sentiment",
                 color_discrete_map={"Positive":"#2ca02c","Neutral":"#9e9e9e","Negative":"#d62728"})
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Sentiment trend over time")
    dated = filtered.dropna(subset=["date"]).copy()
    if dated.empty:
        st.info("Add a valid date column to display the trend.")
    else:
        trend = dated.groupby([pd.Grouper(key="date", freq="D"), "sentiment"]).size().reset_index(name="reviews")
        fig = px.line(trend, x="date", y="reviews", color="sentiment", markers=True,
                      color_discrete_map={"Positive":"#2ca02c","Neutral":"#9e9e9e","Negative":"#d62728"})
        st.plotly_chart(fig, use_container_width=True)

st.subheader("Most common words")
good, bad = st.columns(2)
with good:
    st.markdown("**😊 Positive reviews**")
    words = common_words(filtered.loc[filtered.sentiment == "Positive", "review"])
    if words.empty:
        st.info("No positive-review words to show.")
    else:
        st.bar_chart(words.set_index("word"))
with bad:
    st.markdown("**☹️ Negative reviews**")
    words = common_words(filtered.loc[filtered.sentiment == "Negative", "review"])
    if words.empty:
        st.info("No negative-review words to show.")
    else:
        st.bar_chart(words.set_index("word"))

st.subheader("Most negative reviews")
negative_reviews = filtered[filtered["sentiment"] == "Negative"].sort_values("sentiment_score").head(10)
if negative_reviews.empty:
    st.info("No negative reviews in the current filter.")                                       
else:
    display_cols = [c for c in ["date", "product", "rating", "sentiment_score", "review"] if c in negative_reviews.columns]
    st.dataframe(negative_reviews[display_cols], use_container_width=True, hide_index=True)

st.subheader("🤖 Complaint themes (Gemini)")
st.caption("Optional AI grouping of negative reviews into five complaint themes. Your review text is sent to Gemini only when you request this analysis.")
if st.button("Group negative complaints into 5 themes", disabled=not bool(gemini_key)):
    complaints = filtered.loc[filtered.sentiment == "Negative", "review"].tolist()
    if not complaints:
        st.info("There are no negative reviews in the current filter.")
    else:
        with st.spinner("Gemini is grouping the complaints..."):
            themes = gemini_themes(complaints, gemini_key)
        if not themes.empty:
            st.dataframe(themes, use_container_width=True, hide_index=True)

with st.expander("View analyzed reviews"):
    st.dataframe(filtered, use_container_width=True, hide_index=True)

sXt.download_button("⬇️ Download analyzed reviews", filtered.to_csv(index=False).encode("utf-8"), "analyzed_reviews.csv", "text/csv")
