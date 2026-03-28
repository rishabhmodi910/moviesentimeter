import csv
import json
import os
import re
from datetime import datetime


RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")
SUMMARY_CSV = os.path.join(RUNS_DIR, "summary.csv")

CSV_COLUMNS = [
    "timestamp", "content_type", "topic", "episode",
    "tweets_fetched", "geo_resolved", "geo_resolved_pct", "top_country",
    "spam_filtered", "spam_pct",
    "off_topic_filtered", "off_topic_pct",
    "relevant_tweets",
    "critics", "influencers", "audience",
    "positive_pct", "negative_pct", "neutral_pct", "mixed_pct",
    "rating", "rating_label", "verdict",
]


def _safe_filename(topic: str) -> str:
    """Convert a topic name into a filesystem-safe string."""
    name = re.sub(r"[^\w\s-]", "", topic).strip().lower()
    name = re.sub(r"[\s]+", "_", name)
    return name[:60]


def export_run(
    content_type: str,
    topic: str,
    episode: str | None,
    query: str,
    num_requested: int,
    tweets_fetched: list[dict],
    geo_stats: dict,
    filter_stats: dict | None,
    llm_stats: dict,
    classification_summary: dict,
    relevant_tweets: list[dict],
    review: dict,
) -> dict[str, str]:
    """
    Export a complete run to both JSON and CSV.
    Returns dict with 'json_path' and 'csv_path'.
    """
    os.makedirs(RUNS_DIR, exist_ok=True)
    now = datetime.now()
    ts = now.strftime("%Y-%m-%d_%H-%M-%S")
    safe_name = _safe_filename(topic)

    # --- Full JSON export ---
    json_filename = f"{safe_name}_{ts}.json"
    json_path = os.path.join(RUNS_DIR, json_filename)

    run_data = {
        "meta": {
            "timestamp": now.isoformat(),
            "content_type": content_type,
            "topic": topic,
            "episode": episode,
            "search_query": query,
            "tweets_requested": num_requested,
            "tweets_fetched": len(tweets_fetched),
        },
        "pipeline_stats": {
            "geo": geo_stats,
            "spam_filter": filter_stats,
            "relevance_filter": llm_stats,
            "classification": classification_summary,
        },
        "review": review,
        "tweets": [
            _slim_tweet(t) for t in relevant_tweets
        ],
    }

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(run_data, f, indent=2, ensure_ascii=False)

    # --- Append to summary CSV ---
    top_country = ""
    dist = geo_stats.get("country_distribution", {})
    if dist:
        top_country = next(iter(dist))

    row = {
        "timestamp": now.isoformat(),
        "content_type": content_type,
        "topic": topic,
        "episode": episode or "",
        "tweets_fetched": len(tweets_fetched),
        "geo_resolved": geo_stats.get("resolved", 0),
        "geo_resolved_pct": round(geo_stats.get("resolved_pct", 0), 1),
        "top_country": top_country,
        "spam_filtered": filter_stats.get("flagged", 0) if filter_stats else 0,
        "spam_pct": round(filter_stats.get("flagged_pct", 0), 1) if filter_stats else 0,
        "off_topic_filtered": llm_stats.get("irrelevant", 0),
        "off_topic_pct": round(llm_stats.get("irrelevant_pct", 0), 1),
        "relevant_tweets": llm_stats.get("relevant", 0),
        "critics": classification_summary.get("critic", 0),
        "influencers": classification_summary.get("influencer", 0),
        "audience": classification_summary.get("audience", 0),
        "positive_pct": review.get("sentiment_breakdown", {}).get("positive", "0%").rstrip("%"),
        "negative_pct": review.get("sentiment_breakdown", {}).get("negative", "0%").rstrip("%"),
        "neutral_pct": review.get("sentiment_breakdown", {}).get("neutral", "0%").rstrip("%"),
        "mixed_pct": review.get("sentiment_breakdown", {}).get("mixed", "0%").rstrip("%"),
        "rating": review.get("rating", ""),
        "rating_label": review.get("rating_label", ""),
        "verdict": review.get("verdict", "")[:200],
    }

    write_header = not os.path.exists(SUMMARY_CSV)
    with open(SUMMARY_CSV, "a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS)
        if write_header:
            writer.writeheader()
        writer.writerow(row)

    return {"json_path": json_path, "csv_path": SUMMARY_CSV}


def _slim_tweet(tweet: dict) -> dict:
    """Keep only the fields useful for analysis and future DB import."""
    return {
        "id": tweet.get("id"),
        "text": tweet.get("text"),
        "created_at": tweet.get("created_at"),
        "metrics": tweet.get("metrics", {}),
        "author_username": tweet.get("author", {}).get("username"),
        "author_followers": tweet.get("author", {}).get("followers"),
        "author_verified": tweet.get("author", {}).get("verified"),
        "category": tweet.get("category"),
        "sentiment": tweet.get("llm_sentiment"),
        "confidence": tweet.get("llm_confidence"),
        "reason": tweet.get("llm_reason"),
        "geo_country": tweet.get("geo_country"),
        "geo_country_name": tweet.get("geo_country_name"),
        "geo_raw_location": tweet.get("geo_raw_location"),
    }
