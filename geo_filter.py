import re


# Country data: ISO code -> (display name, [match patterns])
# Patterns are lowercase strings matched against the user's profile location.
# Includes: country name in English, native language, major cities, flag emojis.
COUNTRY_DATA = {
    "IN": ("India", [
        "india", "bharat", "mumbai", "delhi", "bangalore", "bengaluru",
        "hyderabad", "chennai", "kolkata", "pune", "ahmedabad", "jaipur",
        "lucknow", "chandigarh", "kochi", "goa", "bhopal", "indore",
        "nagpur", "surat", "patna", "coimbatore", "trivandrum",
        "thiruvananthapuram", "visakhapatnam", "vizag", "noida", "gurgaon",
        "gurugram", "new delhi", "navi mumbai", "thane", "\U0001f1ee\U0001f1f3",
    ]),
    "US": ("United States", [
        "united states", "usa", "u.s.a", "u.s.", "america",
        "new york", "los angeles", "chicago", "houston", "phoenix",
        "san francisco", "seattle", "boston", "miami", "atlanta",
        "dallas", "denver", "las vegas", "portland", "austin",
        "san diego", "philadelphia", "washington dc", "d.c.", "brooklyn",
        "manhattan", "california", "texas", "florida", "nyc", "la",
        "sf", "\U0001f1fa\U0001f1f8",
    ]),
    "GB": ("United Kingdom", [
        "united kingdom", "uk", "u.k.", "england", "scotland", "wales",
        "london", "manchester", "birmingham", "leeds", "liverpool",
        "glasgow", "edinburgh", "bristol", "cardiff", "belfast",
        "britain", "british", "\U0001f1ec\U0001f1e7",
    ]),
    "NO": ("Norway", [
        "norway", "norge", "noreg", "oslo", "bergen", "trondheim",
        "stavanger", "kristiansand", "drammen", "tromsø", "tromso",
        "fredrikstad", "sandnes", "bodø", "bodo", "ålesund", "alesund",
        "\U0001f1f3\U0001f1f4",
    ]),
    "SE": ("Sweden", [
        "sweden", "sverige", "stockholm", "gothenburg", "göteborg",
        "malmö", "malmo", "uppsala", "\U0001f1f8\U0001f1ea",
    ]),
    "DK": ("Denmark", [
        "denmark", "danmark", "copenhagen", "københavn", "aarhus",
        "odense", "\U0001f1e9\U0001f1f0",
    ]),
    "DE": ("Germany", [
        "germany", "deutschland", "berlin", "munich", "münchen",
        "hamburg", "frankfurt", "cologne", "köln", "\U0001f1e9\U0001f1ea",
    ]),
    "FR": ("France", [
        "france", "paris", "marseille", "lyon", "toulouse", "nice",
        "\U0001f1eb\U0001f1f7",
    ]),
    "CA": ("Canada", [
        "canada", "toronto", "vancouver", "montreal", "montréal",
        "calgary", "ottawa", "edmonton", "\U0001f1e8\U0001f1e6",
    ]),
    "AU": ("Australia", [
        "australia", "sydney", "melbourne", "brisbane", "perth",
        "adelaide", "canberra", "\U0001f1e6\U0001f1fa",
    ]),
    "AE": ("UAE", [
        "uae", "u.a.e", "dubai", "abu dhabi", "sharjah",
        "united arab emirates", "\U0001f1e6\U0001f1ea",
    ]),
    "PK": ("Pakistan", [
        "pakistan", "karachi", "lahore", "islamabad", "rawalpindi",
        "faisalabad", "peshawar", "\U0001f1f5\U0001f1f0",
    ]),
    "BD": ("Bangladesh", [
        "bangladesh", "dhaka", "chittagong", "chattogram", "\U0001f1e7\U0001f1e9",
    ]),
    "NL": ("Netherlands", [
        "netherlands", "nederland", "amsterdam", "rotterdam",
        "the hague", "den haag", "utrecht", "\U0001f1f3\U0001f1f1",
    ]),
    "JP": ("Japan", [
        "japan", "tokyo", "osaka", "kyoto", "yokohama", "\U0001f1ef\U0001f1f5",
    ]),
    "BR": ("Brazil", [
        "brazil", "brasil", "são paulo", "sao paulo", "rio de janeiro",
        "rio", "brasilia", "\U0001f1e7\U0001f1f7",
    ]),
    "NG": ("Nigeria", [
        "nigeria", "lagos", "abuja", "kano", "\U0001f1f3\U0001f1ec",
    ]),
    "ZA": ("South Africa", [
        "south africa", "johannesburg", "cape town", "durban",
        "pretoria", "\U0001f1ff\U0001f1e6",
    ]),
    "SG": ("Singapore", [
        "singapore", "\U0001f1f8\U0001f1ec",
    ]),
    "FI": ("Finland", [
        "finland", "suomi", "helsinki", "espoo", "tampere",
        "\U0001f1eb\U0001f1ee",
    ]),
}

# Locations that are clearly not real places
JUNK_LOCATIONS = {
    "earth", "worldwide", "global", "everywhere", "the internet",
    "internet", "online", "here", "there", "nowhere", "somewhere",
    "home", "mars", "moon", "heaven", "hell", "narnia", "hogwarts",
    "wakanda", "mordor", "gotham", "metaverse", "the void", "space",
}


class GeoFilter:
    """
    Tags tweets with a resolved country based on the author's profile location.
    Optionally filters to only include tweets from specific countries.
    """

    def __init__(self, target_countries: list[str] | None = None):
        """
        target_countries: List of ISO country codes (e.g., ["IN", "US"]) to keep.
                          If None, all tweets are kept but still tagged.
        """
        self.target_countries = (
            {c.upper() for c in target_countries} if target_countries else None
        )

    def resolve_country(self, location: str) -> tuple[str | None, str | None]:
        """
        Attempt to resolve a profile location string to a country.
        Returns (country_code, country_name) or (None, None) if unresolvable.
        """
        if not location:
            return None, None

        loc_lower = location.lower().strip()

        if loc_lower in JUNK_LOCATIONS:
            return None, None

        for code, (name, patterns) in COUNTRY_DATA.items():
            for pattern in patterns:
                if pattern in loc_lower:
                    return code, name

        return None, None

    def tag_tweets(self, tweets: list[dict]) -> list[dict]:
        """Add geo_country and geo_country_name to each tweet."""
        tagged = []
        for tweet in tweets:
            location = tweet.get("author", {}).get("location", "")
            code, name = self.resolve_country(location)
            tagged.append({
                **tweet,
                "geo_country": code,
                "geo_country_name": name,
                "geo_raw_location": location,
            })
        return tagged

    def filter_tweets(self, tweets: list[dict]) -> dict:
        """
        Tag all tweets with geo data. If target_countries is set,
        separate into matched vs. other tweets.
        """
        tagged = self.tag_tweets(tweets)

        if self.target_countries is None:
            return {
                "matched_tweets": tagged,
                "other_tweets": [],
                "stats": self._compute_stats(tagged, []),
            }

        matched = [t for t in tagged if t["geo_country"] in self.target_countries]
        other = [t for t in tagged if t["geo_country"] not in self.target_countries]

        return {
            "matched_tweets": matched,
            "other_tweets": other,
            "stats": self._compute_stats(matched, other),
        }

    def _compute_stats(self, matched: list[dict], other: list[dict]) -> dict:
        total = len(matched) + len(other)
        all_tweets = matched + other

        country_counts: dict[str, int] = {}
        unknown_count = 0
        for tweet in all_tweets:
            code = tweet.get("geo_country")
            if code:
                name = tweet.get("geo_country_name", code)
                country_counts[name] = country_counts.get(name, 0) + 1
            else:
                unknown_count += 1

        return {
            "total": total,
            "matched": len(matched),
            "other": len(other),
            "resolved": total - unknown_count,
            "unknown": unknown_count,
            "resolved_pct": (total - unknown_count) / total * 100 if total else 0,
            "country_distribution": dict(
                sorted(country_counts.items(), key=lambda x: x[1], reverse=True)
            ),
        }

    def format_geo_report(self, stats: dict) -> str:
        lines = [
            "",
            "-" * 60,
            "  GEOGRAPHIC DISTRIBUTION",
            "-" * 60,
            f"  Total tweets         : {stats['total']}",
            f"  Location resolved    : {stats['resolved']} ({stats['resolved_pct']:.1f}%)",
            f"  Location unknown     : {stats['unknown']}",
        ]

        if self.target_countries:
            lines.append(f"  From target region   : {stats['matched']}")
            lines.append(f"  From other regions   : {stats['other']}")

        dist = stats.get("country_distribution", {})
        if dist:
            lines.append("")
            lines.append("  Top countries:")
            for country, count in list(dist.items())[:10]:
                pct = count / stats["total"] * 100 if stats["total"] else 0
                lines.append(f"    {country:20s}: {count:4d}  ({pct:.1f}%)")

        lines.append("-" * 60)
        return "\n".join(lines)
