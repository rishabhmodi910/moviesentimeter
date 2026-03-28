import argparse
import json
import os
import sys

from dotenv import load_dotenv
from colorama import init as colorama_init, Fore, Style

from twitter_client import TwitterClient
from tweet_filter import TweetFilter
from tweet_classifier import TweetClassifier
from llm_analyzer import LLMAnalyzer
from review_generator import ReviewGenerator
from geo_filter import GeoFilter
from exporter import export_run

CONTENT_TYPES = ["movie", "podcast", "general"]


def main():
    colorama_init()
    load_dotenv()

    parser = argparse.ArgumentParser(
        description="Analyze Twitter/X sentiment about a movie, podcast, or any topic."
    )
    parser.add_argument("topic", nargs="?", default=None,
                        help="Name of the movie, podcast, or topic to search for")
    parser.add_argument(
        "-t", "--type", dest="content_type", choices=CONTENT_TYPES, default=None,
        help="Content type: movie, podcast, or general (default: movie)",
    )
    parser.add_argument(
        "-n", "--num-tweets", type=int, default=None,
        help="Number of tweets to analyze (default: 100)",
    )
    parser.add_argument(
        "-k", "--keywords", nargs="*", default=None,
        help="Additional keywords to include in the search (e.g. short forms, hashtags)",
    )
    parser.add_argument(
        "--episode", default=None,
        help="Podcast episode name or number (only for --type podcast)",
    )
    parser.add_argument(
        "--country", nargs="*", default=None,
        help="Filter tweets to specific countries (ISO codes, e.g. IN US GB NO)",
    )
    parser.add_argument(
        "--json", dest="json_output", action="store_true",
        help="Output raw JSON instead of formatted report",
    )
    parser.add_argument(
        "--no-filter", dest="no_filter", action="store_true",
        help="Disable bot/spam filtering",
    )
    parser.add_argument(
        "--spam-threshold", type=int, default=60,
        help="Spam score threshold 0-100 (default: 60). Lower = stricter filtering",
    )
    args = parser.parse_args()

    # --- Interactive prompts for values not provided via CLI ---

    if args.content_type is None:
        choice = _prompt(
            "Content type — [1] Movie  [2] Podcast  [3] General  [1]: "
        )
        args.content_type = {"2": "podcast", "3": "general"}.get(choice, "movie")

    if not args.topic:
        label = {
            "movie": "movie name",
            "podcast": "podcast name",
            "general": "topic / keyword",
        }[args.content_type]
        args.topic = _prompt(f"Enter {label}: ", required=True)

    if args.content_type == "podcast" and not args.episode:
        ep = _prompt("Episode name or number (Enter to skip): ")
        args.episode = ep if ep else None

    if args.keywords is None:
        kw = _prompt("Additional keywords/short forms (comma-separated, or Enter to skip): ")
        args.keywords = [k.strip() for k in kw.split(",") if k.strip()] if kw else []

    if args.num_tweets is None:
        n = _prompt("Number of tweets to analyze [100]: ")
        args.num_tweets = int(n) if n.isdigit() else 100

    if args.country is None:
        geo = _prompt("Filter by country codes (space-separated, e.g. IN US, or Enter to skip): ")
        args.country = geo.upper().split() if geo.strip() else None

    # --- API key validation ---

    bearer_token = os.getenv("TWITTER_BEARER_TOKEN")
    if not bearer_token or bearer_token == "your_bearer_token_here":
        print(f"{Fore.RED}Error: TWITTER_BEARER_TOKEN not set.{Style.RESET_ALL}")
        print("1. Get a Bearer Token from https://developer.x.com/en/portal/dashboard")
        print("2. Copy .env.example to .env and paste your token there.")
        sys.exit(1)

    groq_api_key = os.getenv("GROQ_API_KEY")
    if not groq_api_key or groq_api_key == "your_groq_api_key_here":
        print(f"{Fore.RED}Error: GROQ_API_KEY not set.{Style.RESET_ALL}")
        print("1. Get a free API key from https://console.groq.com/keys")
        print("2. Add it to your .env file.")
        sys.exit(1)

    # --- Build search query ---

    topic_display = args.topic
    if args.content_type == "podcast" and args.episode:
        topic_display = f"{args.topic} — Episode: {args.episode}"

    search_terms = [args.topic]
    if args.content_type == "podcast" and args.episode:
        search_terms.append(args.episode)
    if args.keywords:
        search_terms.extend(args.keywords)
    query = " OR ".join(f'"{term}"' for term in search_terms)

    ct_label = args.content_type.capitalize()
    print(f"\n{Fore.CYAN}{ct_label}:{Style.RESET_ALL} {topic_display}")
    print(f"{Fore.CYAN}Search query:{Style.RESET_ALL} {query}")
    print(f"{Fore.CYAN}Max tweets:{Style.RESET_ALL} {args.num_tweets}")
    if args.country:
        print(f"{Fore.CYAN}Geo filter:{Style.RESET_ALL} {', '.join(args.country)}")
    print()

    # --- Fetch tweets ---

    twitter = TwitterClient(bearer_token)
    try:
        tweets = twitter.search_tweets(query, max_results=args.num_tweets)
    except Exception as e:
        print(f"{Fore.RED}Twitter API error: {e}{Style.RESET_ALL}")
        sys.exit(1)

    if not tweets:
        print(f"{Fore.YELLOW}No tweets found for '{args.topic}'. Try different keywords.{Style.RESET_ALL}")
        sys.exit(0)

    print(f"{Fore.GREEN}Found {len(tweets)} tweets.{Style.RESET_ALL}")

    # --- Geo tagging + optional filtering ---

    geo_filter = GeoFilter(target_countries=args.country)
    geo_result = geo_filter.filter_tweets(tweets)
    geo_stats = geo_result["stats"]

    if geo_stats["resolved"] > 0 or args.country:
        print(colorize_report(geo_filter.format_geo_report(geo_stats)))

    if args.country:
        tweets = geo_result["matched_tweets"]
        if not tweets:
            print(f"{Fore.YELLOW}No tweets from {', '.join(args.country)}. "
                  f"Try broader keywords or remove the country filter.{Style.RESET_ALL}")
            sys.exit(0)
        print(f"{Fore.GREEN}Proceeding with {len(tweets)} tweets from target region(s).{Style.RESET_ALL}\n")
    else:
        tweets = geo_result["matched_tweets"]

    # --- Bot / spam filtering ---

    filter_stats = None
    if not args.no_filter:
        print(f"{Fore.CYAN}Filtering bots and spam (threshold: {args.spam_threshold})...{Style.RESET_ALL}")
        tweet_filter = TweetFilter(threshold=args.spam_threshold)
        filter_result = tweet_filter.filter_tweets(tweets)
        filter_stats = filter_result["stats"]

        print(colorize_report(tweet_filter.format_filter_report(filter_stats)))

        tweets_to_analyze = filter_result["clean_tweets"]
        if not tweets_to_analyze:
            print(f"{Fore.YELLOW}All tweets were filtered as spam/bot. Try lowering --spam-threshold.{Style.RESET_ALL}")
            sys.exit(0)
    else:
        tweets_to_analyze = tweets

    # --- LLM-based relevance filtering + sentiment analysis ---

    print(f"\n{Fore.CYAN}Analyzing tweets with AI (Qwen via Groq)...{Style.RESET_ALL}")
    print(f"{Fore.CYAN}This performs relevance filtering and sentiment analysis in one pass.{Style.RESET_ALL}\n")

    llm = LLMAnalyzer(api_key=groq_api_key, content_type=args.content_type)
    llm_result = llm.analyze(args.topic, tweets_to_analyze)

    print(colorize_report(
        LLMAnalyzer.format_relevance_report(llm_result["stats"], content_type=args.content_type)
    ))

    relevant_tweets = llm_result["relevant_tweets"]
    if not relevant_tweets:
        print(f"{Fore.YELLOW}No relevant tweets found about '{args.topic}' after AI filtering.{Style.RESET_ALL}")
        sys.exit(0)

    # --- Classify relevant tweets ---

    critic_names = _load_critics_config()
    classifier = TweetClassifier(critic_usernames=critic_names)
    classification = classifier.classify(relevant_tweets)

    print(colorize_report(classifier.format_classification_report(classification["summary"])))

    print(f"\n{Fore.GREEN}Aggregating results for {len(relevant_tweets)} relevant tweets...{Style.RESET_ALL}\n")

    analysis = LLMAnalyzer.aggregate_categorized(classification["buckets"])

    # --- Generate and print report ---

    generator = ReviewGenerator(content_type=args.content_type)
    review = generator.generate(topic_display, analysis, geo_stats=geo_stats)

    if args.json_output:
        print(json.dumps(review, indent=2))
    else:
        report = generator.format_report(review)
        print(colorize_report(report))

    # --- Export results to JSON + CSV ---

    paths = export_run(
        content_type=args.content_type,
        topic=args.topic,
        episode=getattr(args, "episode", None),
        query=query,
        num_requested=args.num_tweets,
        tweets_fetched=tweets,
        geo_stats=geo_stats,
        filter_stats=filter_stats,
        llm_stats=llm_result["stats"],
        classification_summary=classification["summary"],
        relevant_tweets=relevant_tweets,
        review=review,
    )

    print(f"\n{Fore.GREEN}Results saved:{Style.RESET_ALL}")
    print(f"  JSON : {paths['json_path']}")
    print(f"  CSV  : {paths['csv_path']}")


def _prompt(message: str, required: bool = False) -> str:
    """Prompt the user for input with colored text."""
    while True:
        value = input(f"{Fore.YELLOW}{message}{Style.RESET_ALL}").strip()
        if value or not required:
            return value
        print(f"{Fore.RED}  This field is required.{Style.RESET_ALL}")


def _load_critics_config() -> list[str]:
    """Load critic usernames from the config file (critics.txt)."""
    config_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "critics.txt")
    names = []
    try:
        with open(config_path) as f:
            for line in f:
                line = line.strip()
                if line and not line.startswith("#"):
                    names.append(line)
    except FileNotFoundError:
        pass
    return names


def colorize_report(report: str) -> str:
    """Add terminal colors to the formatted report."""
    lines = report.split("\n")
    colored = []
    for line in lines:
        if line.startswith("="):
            colored.append(f"{Fore.CYAN}{line}{Style.RESET_ALL}")
        elif line.strip().endswith("REVIEW:") or "REVIEW:" in line:
            colored.append(f"{Fore.CYAN}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("VERDICT"):
            colored.append(f"{Fore.YELLOW}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("TOP POSITIVE"):
            colored.append(f"{Fore.GREEN}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("TOP NEGATIVE"):
            colored.append(f"{Fore.RED}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("TWEET QUALITY"):
            colored.append(f"{Fore.MAGENTA}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("AI RELEVANCE FILTER"):
            colored.append(f"{Fore.MAGENTA}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("GEOGRAPHIC"):
            colored.append(f"{Fore.MAGENTA}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif "Off-topic removed" in line:
            colored.append(f"{Fore.RED}{line}{Style.RESET_ALL}")
        elif "Relevant to" in line:
            colored.append(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
        elif "Location resolved" in line:
            colored.append(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
        elif "Location unknown" in line:
            colored.append(f"{Fore.YELLOW}{line}{Style.RESET_ALL}")
        elif "From target region" in line:
            colored.append(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
        elif "From other regions" in line:
            colored.append(f"{Fore.RED}{line}{Style.RESET_ALL}")
        elif "Top countries:" in line:
            colored.append(f"{Fore.CYAN}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("TWEET CLASSIFICATION"):
            colored.append(f"{Fore.MAGENTA}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("BREAKDOWN BY CATEGORY"):
            colored.append(f"{Fore.MAGENTA}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("[CRITICS]") or line.strip().startswith("[MOVIE CRITICS]"):
            colored.append(f"{Fore.YELLOW}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("[INFLUENCERS]"):
            colored.append(f"{Fore.CYAN}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif line.strip().startswith("[GENERAL AUDIENCE]"):
            colored.append(f"{Fore.BLUE}{Style.BRIGHT}{line}{Style.RESET_ALL}")
        elif "Flagged as spam" in line:
            colored.append(f"{Fore.RED}{line}{Style.RESET_ALL}")
        elif "Clean tweets kept" in line:
            colored.append(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
        elif "Critics" in line and ":" in line:
            colored.append(f"{Fore.YELLOW}{line}{Style.RESET_ALL}")
        elif "Influencers" in line and ":" in line:
            colored.append(f"{Fore.CYAN}{line}{Style.RESET_ALL}")
        elif line.startswith("-"):
            colored.append(f"{Fore.CYAN}{line}{Style.RESET_ALL}")
        elif "Rating" in line and ":" in line:
            colored.append(f"{Fore.YELLOW}{line}{Style.RESET_ALL}")
        elif "Positive" in line and ":" in line:
            colored.append(f"{Fore.GREEN}{line}{Style.RESET_ALL}")
        elif "Negative" in line and ":" in line:
            colored.append(f"{Fore.RED}{line}{Style.RESET_ALL}")
        else:
            colored.append(line)
    return "\n".join(colored)


if __name__ == "__main__":
    main()
