import tweepy
from datetime import datetime, timezone


class TwitterClient:
    """Fetches tweets from Twitter/X API v2 using a Bearer Token."""

    def __init__(self, bearer_token: str):
        self.client = tweepy.Client(bearer_token=bearer_token, wait_on_rate_limit=True)

    def search_tweets(self, query: str, max_results: int = 100, lang: str = "en") -> list[dict]:
        """
        Search recent tweets matching the query, including author profile data
        needed for bot/junk filtering.

        Twitter API v2 free/basic tier allows searching tweets from the last 7 days.
        max_results per request is 10-100; we paginate if more are requested.
        """
        full_query = f"{query} lang:{lang} -is:retweet"
        collected = []
        remaining = max_results

        paginator = tweepy.Paginator(
            self.client.search_recent_tweets,
            query=full_query,
            max_results=min(remaining, 100),
            tweet_fields=["created_at", "public_metrics", "lang", "author_id"],
            user_fields=[
                "created_at", "public_metrics", "verified", "description",
                "profile_image_url", "username", "location",
            ],
            expansions=["author_id"],
            sort_order="relevancy",
        )

        for response in paginator:
            if response.data is None:
                break

            users_map = {}
            if response.includes and "users" in response.includes:
                for user in response.includes["users"]:
                    users_map[user.id] = {
                        "username": user.username,
                        "followers": user.public_metrics.get("followers_count", 0) if user.public_metrics else 0,
                        "following": user.public_metrics.get("following_count", 0) if user.public_metrics else 0,
                        "tweet_count": user.public_metrics.get("tweet_count", 0) if user.public_metrics else 0,
                        "account_created": user.created_at.isoformat() if user.created_at else None,
                        "verified": user.verified if hasattr(user, "verified") else False,
                        "has_description": bool(user.description and user.description.strip()),
                        "has_profile_image": bool(
                            user.profile_image_url
                            and "default_profile" not in (user.profile_image_url or "")
                        ),
                        "location": getattr(user, "location", None) or "",
                    }

            for tweet in response.data:
                collected.append({
                    "id": tweet.id,
                    "text": tweet.text,
                    "created_at": tweet.created_at.isoformat() if tweet.created_at else None,
                    "metrics": tweet.public_metrics or {},
                    "author_id": tweet.author_id,
                    "author": users_map.get(tweet.author_id, {}),
                })

            remaining -= len(response.data)
            if remaining <= 0:
                break

        return collected[:max_results]
