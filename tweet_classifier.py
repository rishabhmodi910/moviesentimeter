class TweetClassifier:
    """
    Classifies tweets into three buckets:
      - critic      : Manually specified professional movie critic accounts
      - influencer  : Auto-detected based on follower count, engagement, etc.
      - audience    : Everyone else (general public)
    """

    INFLUENCER_MIN_FOLLOWERS = 10_000
    INFLUENCER_MIN_FOLLOWER_RATIO = 3.0

    CATEGORY_CRITIC = "critic"
    CATEGORY_INFLUENCER = "influencer"
    CATEGORY_AUDIENCE = "audience"
    ALL_CATEGORIES = [CATEGORY_CRITIC, CATEGORY_INFLUENCER, CATEGORY_AUDIENCE]

    def __init__(self, critic_usernames: list[str] | None = None):
        self.critic_usernames = {
            name.lower().lstrip("@") for name in (critic_usernames or [])
        }

    def classify(self, tweets: list[dict]) -> dict:
        """
        Classify tweets into categories.
        Returns a dict keyed by category name, each containing a list of tweets.
        """
        buckets = {cat: [] for cat in self.ALL_CATEGORIES}
        summary = {cat: 0 for cat in self.ALL_CATEGORIES}

        for tweet in tweets:
            category = self._categorize(tweet)
            tweet_with_cat = {**tweet, "category": category}
            buckets[category].append(tweet_with_cat)
            summary[category] += 1

        return {
            "buckets": buckets,
            "summary": {
                "total": len(tweets),
                **{cat: summary[cat] for cat in self.ALL_CATEGORIES},
            },
        }

    def _categorize(self, tweet: dict) -> str:
        author = tweet.get("author", {})
        username = author.get("username", "").lower()

        if username and username in self.critic_usernames:
            return self.CATEGORY_CRITIC

        if self._is_influencer(author):
            return self.CATEGORY_INFLUENCER

        return self.CATEGORY_AUDIENCE

    def _is_influencer(self, author: dict) -> bool:
        if not author:
            return False

        followers = author.get("followers", 0)
        following = author.get("following", 1)

        if followers >= self.INFLUENCER_MIN_FOLLOWERS:
            return True

        # Verified accounts with a decent following are influencers
        if author.get("verified") and followers >= 5_000:
            return True

        # Strong follower-to-following ratio with meaningful audience
        ratio = followers / max(following, 1)
        if ratio >= self.INFLUENCER_MIN_FOLLOWER_RATIO and followers >= 5_000:
            return True

        return False

    def format_classification_report(self, summary: dict) -> str:
        total = summary["total"]
        lines = [
            "",
            "-" * 60,
            "  TWEET CLASSIFICATION",
            "-" * 60,
            f"  Total tweets       : {total}",
        ]
        labels = {
            self.CATEGORY_CRITIC: "Movie Critics",
            self.CATEGORY_INFLUENCER: "Influencers",
            self.CATEGORY_AUDIENCE: "General Audience",
        }
        for cat in self.ALL_CATEGORIES:
            count = summary.get(cat, 0)
            pct = count / total * 100 if total else 0
            lines.append(f"  {labels[cat]:20s}: {count:4d}  ({pct:.1f}%)")

        lines.append("-" * 60)
        return "\n".join(lines)
