import json
import os
import sys
import time

from groq import Groq

SYSTEM_PROMPT_TEMPLATE = """\
You are a tweet analysis engine. You will receive a batch of tweets and the name \
of a {content_type}.
For EACH tweet, determine:

1. **relevant**: Is this tweet genuinely about the {content_type}? (true/false)
   - true if the tweet discusses, reviews, reacts to, or comments on the {content_type}
   - false if the tweet merely uses the name/hashtag but is actually about \
something else (promotions, crypto, unrelated opinions, spam, etc.)

2. **sentiment**: The tweet's sentiment TOWARD THE {content_type_upper} (only if relevant is true):
   - "positive", "negative", "neutral", or "mixed"

3. **confidence**: How confident you are in your assessment:
   - "high", "medium", or "low"

4. **reason**: One short sentence explaining your classification (max 15 words).

IMPORTANT:
- Understand tweets in ANY language (Hindi, Telugu, Tamil, Hinglish, Norwegian, etc.)
- Detect sarcasm — "Wow what a masterpiece, I fell asleep in 10 mins" is NEGATIVE
- If a tweet is not relevant, set sentiment to null
- Respond with ONLY a JSON array, no markdown fences, no extra text\
"""


def _build_system_prompt(content_type: str) -> str:
    return SYSTEM_PROMPT_TEMPLATE.format(
        content_type=content_type,
        content_type_upper=content_type.upper(),
    )


def _build_user_prompt(topic_name: str, content_type: str, tweets: list[dict]) -> str:
    tweet_lines = []
    for i, tweet in enumerate(tweets):
        tweet_lines.append(f'{i}: """{tweet["text"]}"""')

    return (
        f'{content_type.capitalize()}: "{topic_name}"\n\n'
        f"Tweets:\n" + "\n".join(tweet_lines) + "\n\n"
        f"Return a JSON array with {len(tweets)} objects in the same order. "
        f"Each object must have keys: index (int), relevant (bool), "
        f"sentiment (string or null), confidence (string), reason (string)."
    )


class LLMAnalyzer:
    """
    Uses Qwen via Groq to perform relevance filtering and sentiment analysis
    on tweets in a single pass. Processes tweets in batches.
    """

    MODEL = "qwen/qwen3-32b"
    BATCH_SIZE = 25
    MAX_RETRIES = 3

    def __init__(self, api_key: str | None = None, content_type: str = "movie"):
        self.api_key = api_key or os.getenv("GROQ_API_KEY")
        if not self.api_key:
            raise ValueError("GROQ_API_KEY not set")
        self.client = Groq(api_key=self.api_key)
        self.content_type = content_type

    def analyze(self, topic_name: str, tweets: list[dict]) -> dict:
        """
        Analyze all tweets for relevance + sentiment.
        Returns a dict with relevant/irrelevant split and per-tweet results.
        """
        all_results = []
        total_batches = (len(tweets) + self.BATCH_SIZE - 1) // self.BATCH_SIZE

        for batch_idx in range(total_batches):
            start = batch_idx * self.BATCH_SIZE
            end = start + self.BATCH_SIZE
            batch = tweets[start:end]

            batch_results = self._analyze_batch(topic_name, batch, batch_idx + 1, total_batches)
            all_results.extend(batch_results)

        return self._compile_results(tweets, all_results)

    def _analyze_batch(
        self, topic_name: str, batch: list[dict], batch_num: int, total: int
    ) -> list[dict]:
        system_prompt = _build_system_prompt(self.content_type)
        user_prompt = _build_user_prompt(topic_name, self.content_type, batch)

        for attempt in range(1, self.MAX_RETRIES + 1):
            try:
                response = self.client.chat.completions.create(
                    model=self.MODEL,
                    messages=[
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                    temperature=0.1,
                    max_tokens=4096,
                )

                content = response.choices[0].message.content.strip()
                parsed = self._parse_response(content, len(batch))
                return parsed

            except json.JSONDecodeError:
                if attempt < self.MAX_RETRIES:
                    time.sleep(1 * attempt)
                    continue
                return self._fallback_results(len(batch))

            except Exception as e:
                if attempt < self.MAX_RETRIES:
                    time.sleep(2 * attempt)
                    continue
                print(f"  Warning: Batch {batch_num}/{total} failed after retries: {e}",
                      file=sys.stderr)
                return self._fallback_results(len(batch))

        return self._fallback_results(len(batch))

    def _parse_response(self, content: str, expected_count: int) -> list[dict]:
        # Strip markdown fences if the model adds them despite instructions
        if content.startswith("```"):
            lines = content.split("\n")
            lines = [l for l in lines if not l.startswith("```")]
            content = "\n".join(lines)

        # Find the JSON array in the response (Qwen may add thinking text)
        start = content.find("[")
        end = content.rfind("]")
        if start == -1 or end == -1:
            raise json.JSONDecodeError("No JSON array found", content, 0)
        content = content[start:end + 1]

        results = json.loads(content)
        if not isinstance(results, list):
            raise json.JSONDecodeError("Expected JSON array", content, 0)

        validated = []
        for item in results:
            validated.append({
                "relevant": bool(item.get("relevant", True)),
                "sentiment": item.get("sentiment"),
                "confidence": item.get("confidence", "medium"),
                "reason": item.get("reason", ""),
            })

        # Pad if model returned fewer results than expected
        while len(validated) < expected_count:
            validated.append({
                "relevant": True, "sentiment": "neutral",
                "confidence": "low", "reason": "LLM did not return result for this tweet",
            })

        return validated[:expected_count]

    def _fallback_results(self, count: int) -> list[dict]:
        """Conservative fallback: mark everything as relevant+neutral."""
        return [
            {"relevant": True, "sentiment": "neutral",
             "confidence": "low", "reason": "Fallback — LLM call failed"}
            for _ in range(count)
        ]

    def _compile_results(self, tweets: list[dict], llm_results: list[dict]) -> dict:
        relevant = []
        irrelevant = []

        for tweet, llm in zip(tweets, llm_results):
            enriched = {
                **tweet,
                "llm_relevant": llm["relevant"],
                "llm_sentiment": llm.get("sentiment"),
                "llm_confidence": llm["confidence"],
                "llm_reason": llm["reason"],
            }
            if llm["relevant"]:
                relevant.append(enriched)
            else:
                irrelevant.append(enriched)

        return {
            "relevant_tweets": relevant,
            "irrelevant_tweets": irrelevant,
            "stats": {
                "total": len(tweets),
                "relevant": len(relevant),
                "irrelevant": len(irrelevant),
                "irrelevant_pct": len(irrelevant) / len(tweets) * 100 if tweets else 0,
            },
        }

    @staticmethod
    def aggregate(tweets: list[dict]) -> dict:
        """
        Aggregate LLM-analyzed tweets into the same structure ReviewGenerator expects.
        Works on tweets that have llm_sentiment set.
        """
        results = []
        for tweet in tweets:
            sentiment = tweet.get("llm_sentiment") or "neutral"
            label = sentiment if sentiment in ("positive", "negative", "neutral") else "mixed"
            # Map sentiment to a compound-like score for compatibility with review generator
            score_map = {"positive": 0.6, "negative": -0.6, "neutral": 0.0, "mixed": 0.0}
            compound = score_map.get(label, 0.0)

            results.append({
                "tweet_id": tweet["id"],
                "text": tweet["text"],
                "compound": compound,
                "label": label,
                "llm_sentiment": sentiment,
                "llm_confidence": tweet.get("llm_confidence", "medium"),
                "llm_reason": tweet.get("llm_reason", ""),
                "metrics": tweet.get("metrics", {}),
                "category": tweet.get("category"),
                "author": tweet.get("author", {}),
            })

        if not results:
            return _empty_aggregate()

        positive = [r for r in results if r["label"] == "positive"]
        negative = [r for r in results if r["label"] == "negative"]
        neutral = [r for r in results if r["label"] == "neutral"]
        mixed = [r for r in results if r["label"] == "mixed"]

        compounds = [r["compound"] for r in results]
        avg_score = sum(compounds) / len(compounds)

        return {
            "total": len(results),
            "positive_count": len(positive),
            "negative_count": len(negative),
            "neutral_count": len(neutral),
            "mixed_count": len(mixed),
            "positive_pct": len(positive) / len(results) * 100,
            "negative_pct": len(negative) / len(results) * 100,
            "neutral_pct": len(neutral) / len(results) * 100,
            "mixed_pct": len(mixed) / len(results) * 100,
            "average_compound": avg_score,
            "results": results,
            "top_positive": sorted(positive, key=lambda x: x["compound"], reverse=True)[:5],
            "top_negative": sorted(negative, key=lambda x: x["compound"])[:5],
        }

    @staticmethod
    def aggregate_categorized(buckets: dict[str, list[dict]]) -> dict:
        """Aggregate per-category and overall, same shape ReviewGenerator expects."""
        all_tweets = []
        per_category = {}

        for category, tweets in buckets.items():
            if not tweets:
                per_category[category] = _empty_aggregate()
                per_category[category]["category"] = category
                continue

            cat_agg = LLMAnalyzer.aggregate(tweets)
            cat_agg["category"] = category
            per_category[category] = cat_agg
            all_tweets.extend(tweets)

        overall = LLMAnalyzer.aggregate(all_tweets) if all_tweets else _empty_aggregate()
        overall["per_category"] = per_category
        return overall

    @staticmethod
    def format_relevance_report(stats: dict, content_type: str = "topic") -> str:
        lines = [
            "",
            "-" * 60,
            "  AI RELEVANCE FILTER (Qwen)",
            "-" * 60,
            f"  Total tweets analyzed : {stats['total']}",
            f"  Relevant to {content_type:10s}: {stats['relevant']}",
            f"  Off-topic removed     : {stats['irrelevant']} ({stats['irrelevant_pct']:.1f}%)",
            "-" * 60,
        ]
        return "\n".join(lines)


def _empty_aggregate() -> dict:
    return {
        "total": 0,
        "positive_count": 0, "negative_count": 0,
        "neutral_count": 0, "mixed_count": 0,
        "positive_pct": 0, "negative_pct": 0,
        "neutral_pct": 0, "mixed_pct": 0,
        "average_compound": 0,
        "results": [],
        "top_positive": [], "top_negative": [],
    }
