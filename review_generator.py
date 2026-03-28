class ReviewGenerator:
    """Generates a human-readable review from sentiment analysis results."""

    RATING_SCALE = {
        (80, 101): ("Highly Recommended!", 5.0),
        (60, 80):  ("Worth It", 4.0),
        (45, 60):  ("Mixed Reviews", 3.0),
        (25, 45):  ("Below Average", 2.0),
        (0, 25):   ("Skip It", 1.0),
    }

    CATEGORY_LABELS = {
        "critic": "Critics",
        "influencer": "Influencers",
        "audience": "General Audience",
    }

    def __init__(self, content_type: str = "movie"):
        self.content_type = content_type

    def generate(self, topic_name: str, analysis: dict, geo_stats: dict | None = None) -> dict:
        total = analysis["total"]
        pos_pct = analysis["positive_pct"]
        neg_pct = analysis["negative_pct"]
        neu_pct = analysis["neutral_pct"]

        rating_label, rating_score = self._get_rating(pos_pct)
        verdict = self._build_verdict(topic_name, pos_pct, neg_pct, neu_pct, total)
        highlights = self._extract_highlights(analysis)

        mixed_pct = analysis.get("mixed_pct", 0)

        sentiment_breakdown = {
            "positive": f"{pos_pct:.1f}%",
            "negative": f"{neg_pct:.1f}%",
            "neutral": f"{neu_pct:.1f}%",
        }
        if mixed_pct > 0:
            sentiment_breakdown["mixed"] = f"{mixed_pct:.1f}%"

        review = {
            "content_type": self.content_type,
            "topic": topic_name,
            "tweets_analyzed": total,
            "sentiment_breakdown": sentiment_breakdown,
            "rating": f"{rating_score}/5.0",
            "rating_label": rating_label,
            "verdict": verdict,
            "highlights": highlights,
        }

        per_category = analysis.get("per_category")
        if per_category:
            review["category_breakdown"] = {}
            for cat, cat_analysis in per_category.items():
                if cat_analysis["total"] == 0:
                    continue
                cat_pos = cat_analysis["positive_pct"]
                cat_label, cat_score = self._get_rating(cat_pos)
                review["category_breakdown"][cat] = {
                    "label": self.CATEGORY_LABELS.get(cat, cat),
                    "tweets": cat_analysis["total"],
                    "positive": f"{cat_analysis['positive_pct']:.1f}%",
                    "negative": f"{cat_analysis['negative_pct']:.1f}%",
                    "neutral": f"{cat_analysis['neutral_pct']:.1f}%",
                    "rating": f"{cat_score}/5.0",
                    "rating_label": cat_label,
                    "verdict": self._build_category_verdict(cat, cat_analysis),
                }

        if geo_stats:
            review["geo_distribution"] = geo_stats.get("country_distribution", {})

        return review

    def _get_rating(self, positive_pct: float) -> tuple[str, float]:
        for (low, high), (label, score) in self.RATING_SCALE.items():
            if low <= positive_pct < high:
                return label, score
        return "No Rating", 0.0

    def _build_verdict(
        self, topic: str, pos: float, neg: float, neu: float, total: int
    ) -> str:
        if total == 0:
            return f"Not enough tweets found about '{topic}' to form a verdict."

        ct = self.content_type

        if pos >= 70:
            tone = f"Audiences are loving '{topic}'!"
            detail = (
                f"An overwhelming {pos:.0f}% of tweets express positive sentiment. "
                f"This {ct} is generating strong buzz and excitement on social media."
            )
        elif pos >= 50:
            tone = f"'{topic}' is getting a generally positive reception."
            detail = (
                f"{pos:.0f}% of tweets are positive while {neg:.0f}% are negative. "
                f"Most people seem to enjoy it, though it hasn't won everyone over."
            )
        elif pos >= 35:
            tone = f"Opinions on '{topic}' are divided."
            detail = (
                f"With {pos:.0f}% positive, {neg:.0f}% negative, and {neu:.0f}% neutral tweets, "
                f"the audience is split. It works for some but not others."
            )
        elif neg >= 50:
            tone = f"'{topic}' is facing heavy criticism."
            detail = (
                f"A significant {neg:.0f}% of tweets express negative sentiment. "
                f"Audiences seem largely disappointed with this one."
            )
        else:
            tone = f"The response to '{topic}' is lukewarm."
            detail = (
                f"With {neu:.0f}% neutral tweets and only {pos:.0f}% positive, "
                f"this {ct} isn't generating much excitement either way."
            )

        stats = f"Based on {total} tweets analyzed by AI."

        return f"{tone} {detail} {stats}"

    def _build_category_verdict(self, category: str, analysis: dict) -> str:
        total = analysis["total"]
        pos = analysis["positive_pct"]
        neg = analysis["negative_pct"]
        label = self.CATEGORY_LABELS.get(category, category)

        if total == 0:
            return f"No {label.lower()} tweets found."

        if category == "critic":
            if pos >= 65:
                return f"Critics are impressed — {pos:.0f}% positive reviews."
            elif pos >= 40:
                return f"Critics are mixed — {pos:.0f}% positive, {neg:.0f}% negative."
            else:
                return f"Critics are unimpressed — only {pos:.0f}% positive."

        if category == "influencer":
            if pos >= 65:
                return f"Influencers are buzzing positively — {pos:.0f}% positive."
            elif pos >= 40:
                return f"Influencer opinion is split — {pos:.0f}% positive, {neg:.0f}% negative."
            else:
                return f"Influencers are largely critical — only {pos:.0f}% positive."

        # audience
        if pos >= 65:
            return f"The general audience loves it — {pos:.0f}% positive from {total} tweets."
        elif pos >= 40:
            return f"Audience reception is mixed — {pos:.0f}% positive, {neg:.0f}% negative."
        else:
            return f"The audience is disappointed — only {pos:.0f}% positive from {total} tweets."

    def _extract_highlights(self, analysis: dict) -> dict:
        top_pos = [
            {
                "text": t["text"],
                "score": round(t.get("compound", 0), 3),
                "reason": t.get("llm_reason", ""),
            }
            for t in analysis.get("top_positive", [])
        ]
        top_neg = [
            {
                "text": t["text"],
                "score": round(t.get("compound", 0), 3),
                "reason": t.get("llm_reason", ""),
            }
            for t in analysis.get("top_negative", [])
        ]
        return {
            "most_positive_tweets": top_pos,
            "most_negative_tweets": top_neg,
        }

    def format_report(self, review: dict) -> str:
        ct_label = review.get("content_type", "topic").upper()
        topic = review["topic"].upper()

        lines = [
            "",
            "=" * 60,
            f"  {ct_label} REVIEW: {topic}",
            "=" * 60,
            "",
            f"  Tweets Analyzed : {review['tweets_analyzed']}",
            f"  Overall Rating  : {review['rating']} - {review['rating_label']}",
            "",
            "  Overall Sentiment Breakdown:",
            f"    Positive : {review['sentiment_breakdown']['positive']}",
            f"    Negative : {review['sentiment_breakdown']['negative']}",
            f"    Neutral  : {review['sentiment_breakdown']['neutral']}",
        ]
        if "mixed" in review.get("sentiment_breakdown", {}):
            lines.append(f"    Mixed    : {review['sentiment_breakdown']['mixed']}")
        lines.append("")

        categories = review.get("category_breakdown", {})
        if categories:
            lines.append("=" * 60)
            lines.append("  BREAKDOWN BY CATEGORY")
            lines.append("=" * 60)

            category_order = ["critic", "influencer", "audience"]
            for cat in category_order:
                cat_data = categories.get(cat)
                if not cat_data:
                    continue
                lines.append("")
                lines.append(f"  [{cat_data['label'].upper()}]  ({cat_data['tweets']} tweets)")
                lines.append(
                    f"    Positive: {cat_data['positive']}  |  "
                    f"Negative: {cat_data['negative']}  |  "
                    f"Neutral: {cat_data['neutral']}"
                )
                lines.append(f"    Rating: {cat_data['rating']} - {cat_data['rating_label']}")
                lines.append(f"    {cat_data['verdict']}")

            lines.append("")

        geo = review.get("geo_distribution")
        if geo:
            lines.append("=" * 60)
            lines.append("  GEOGRAPHIC BREAKDOWN")
            lines.append("=" * 60)
            for country, count in list(geo.items())[:8]:
                lines.append(f"    {country:20s}: {count}")
            lines.append("")

        lines.extend([
            "-" * 60,
            "  VERDICT",
            "-" * 60,
            f"  {review['verdict']}",
            "",
        ])

        highlights = review.get("highlights", {})

        pos_tweets = highlights.get("most_positive_tweets", [])
        if pos_tweets:
            lines.append("-" * 60)
            lines.append("  TOP POSITIVE TWEETS")
            lines.append("-" * 60)
            for i, t in enumerate(pos_tweets, 1):
                lines.append(f"  {i}. {t['text'][:120]}")
                if t.get("reason"):
                    lines.append(f"     AI: {t['reason']}")
            lines.append("")

        neg_tweets = highlights.get("most_negative_tweets", [])
        if neg_tweets:
            lines.append("-" * 60)
            lines.append("  TOP NEGATIVE TWEETS")
            lines.append("-" * 60)
            for i, t in enumerate(neg_tweets, 1):
                lines.append(f"  {i}. {t['text'][:120]}")
                if t.get("reason"):
                    lines.append(f"     AI: {t['reason']}")
            lines.append("")

        lines.append("=" * 60)
        return "\n".join(lines)
