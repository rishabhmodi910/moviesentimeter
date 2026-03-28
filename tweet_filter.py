import re
from collections import Counter
from datetime import datetime, timezone
from difflib import SequenceMatcher


class TweetFilter:
    """
    Scores each tweet for spam/bot likelihood and filters out junk.

    Each tweet gets a spam_score (0-100). Higher = more likely spam/bot.
    Tweets above the threshold are flagged and optionally removed.
    """

    DEFAULT_THRESHOLD = 60

    def __init__(self, threshold: int = DEFAULT_THRESHOLD):
        self.threshold = threshold
        self._seen_texts: list[str] = []
        self._author_counts: Counter = Counter()

    def filter_tweets(self, tweets: list[dict]) -> dict:
        """
        Score and filter a batch of tweets.
        Returns a dict with clean tweets, flagged tweets, and stats.
        """
        self._seen_texts.clear()
        self._author_counts.clear()

        # Pre-compute author frequency
        for tweet in tweets:
            self._author_counts[tweet.get("author_id")] += 1

        scored = []
        for tweet in tweets:
            reasons = []
            score = self._compute_spam_score(tweet, reasons)
            scored.append({
                **tweet,
                "spam_score": score,
                "spam_reasons": reasons,
                "is_spam": score >= self.threshold,
            })

        clean = [t for t in scored if not t["is_spam"]]
        flagged = [t for t in scored if t["is_spam"]]

        return {
            "clean_tweets": clean,
            "flagged_tweets": flagged,
            "stats": {
                "total": len(tweets),
                "clean": len(clean),
                "flagged": len(flagged),
                "flagged_pct": len(flagged) / len(tweets) * 100 if tweets else 0,
                "avg_spam_score": sum(t["spam_score"] for t in scored) / len(scored) if scored else 0,
            },
        }

    def _compute_spam_score(self, tweet: dict, reasons: list[str]) -> int:
        score = 0
        text = tweet.get("text", "")
        author = tweet.get("author", {})

        score += self._check_account_signals(author, reasons)
        score += self._check_tweet_signals(text, reasons)
        score += self._check_behavioral_signals(tweet, text, reasons)

        return min(score, 100)

    def _check_account_signals(self, author: dict, reasons: list[str]) -> int:
        score = 0
        if not author:
            return score

        followers = author.get("followers", 0)
        following = author.get("following", 0)
        tweet_count = author.get("tweet_count", 0)

        if followers < 5:
            score += 20
            reasons.append(f"Very low followers ({followers})")
        elif followers < 20:
            score += 10
            reasons.append(f"Low followers ({followers})")

        if following > 0 and followers > 0:
            ratio = following / followers
            if ratio > 50:
                score += 20
                reasons.append(f"Suspicious follow ratio ({following}/{followers})")
            elif ratio > 10:
                score += 10
                reasons.append(f"High follow ratio ({following}/{followers})")

        if not author.get("has_description"):
            score += 10
            reasons.append("No bio/description")

        if not author.get("has_profile_image"):
            score += 10
            reasons.append("Default profile image")

        created = author.get("account_created")
        if created:
            try:
                created_dt = datetime.fromisoformat(created)
                age_days = (datetime.now(timezone.utc) - created_dt).days
                if age_days < 30:
                    score += 25
                    reasons.append(f"Account only {age_days} days old")
                elif age_days < 90:
                    score += 10
                    reasons.append(f"Account {age_days} days old")
            except (ValueError, TypeError):
                pass

        # High volume from new/small accounts is suspicious
        if tweet_count > 10000 and followers < 50:
            score += 15
            reasons.append("Extremely high tweet volume for follower count")

        username = author.get("username", "")
        if re.search(r"\d{6,}$", username):
            score += 15
            reasons.append(f"Username ends with many digits ({username})")

        return score

    def _check_tweet_signals(self, text: str, reasons: list[str]) -> int:
        score = 0

        hashtags = re.findall(r"#\w+", text)
        if len(hashtags) > 5:
            score += 20
            reasons.append(f"Excessive hashtags ({len(hashtags)})")
        elif len(hashtags) > 3:
            score += 8
            reasons.append(f"Many hashtags ({len(hashtags)})")

        urls = re.findall(r"http\S+", text)
        if len(urls) > 2:
            score += 15
            reasons.append(f"Multiple URLs ({len(urls)})")

        mentions = re.findall(r"@\w+", text)
        if len(mentions) > 4:
            score += 15
            reasons.append(f"Excessive mentions ({len(mentions)})")

        stripped = re.sub(r"http\S+|@\w+|#\w+|\s+", "", text)
        if len(stripped) < 10:
            score += 15
            reasons.append("Very little actual text content")

        alpha = re.sub(r"[^a-zA-Z]", "", text)
        if len(alpha) > 10 and alpha.upper() == alpha:
            score += 10
            reasons.append("ALL CAPS text")

        promo_patterns = [
            r"(?i)\bfollow\s+(me|us|back)\b",
            r"(?i)\b(check\s+out|click|visit)\s+(my|this|the)\s+(link|bio|page|channel)\b",
            r"(?i)\b(free|giveaway|win|prize|earn)\b.*\b(click|link|bio)\b",
            r"(?i)\bDM\s+(me|us)\s+for\b",
            r"(?i)\buse\s+code\b",
        ]
        for pattern in promo_patterns:
            if re.search(pattern, text):
                score += 20
                reasons.append("Promotional/spam language detected")
                break

        return score

    def _check_behavioral_signals(self, tweet: dict, text: str, reasons: list[str]) -> int:
        score = 0

        author_id = tweet.get("author_id")
        if author_id and self._author_counts.get(author_id, 0) > 3:
            count = self._author_counts[author_id]
            score += min(count * 5, 25)
            reasons.append(f"Author posted {count} tweets in results (flooding)")

        cleaned = re.sub(r"http\S+|@\w+|#\w+", "", text).strip().lower()
        for seen in self._seen_texts:
            similarity = SequenceMatcher(None, cleaned, seen).ratio()
            if similarity > 0.85:
                score += 25
                reasons.append("Near-duplicate of another tweet")
                break
        self._seen_texts.append(cleaned)

        return score

    def format_filter_report(self, stats: dict) -> str:
        lines = [
            "",
            "-" * 60,
            "  TWEET QUALITY FILTER RESULTS",
            "-" * 60,
            f"  Total tweets fetched : {stats['total']}",
            f"  Clean tweets kept    : {stats['clean']}",
            f"  Flagged as spam/bot  : {stats['flagged']} ({stats['flagged_pct']:.1f}%)",
            f"  Avg spam score       : {stats['avg_spam_score']:.1f}/100",
            "-" * 60,
        ]
        return "\n".join(lines)
