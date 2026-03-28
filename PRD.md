# Product Requirements Document

## Buzz Analyzer

| Field | Value |
|---|---|
| **Document Owner** | Product Team |
| **Status** | Draft |
| **Version** | 2.0 |
| **Last Updated** | March 2026 |

---

## 1. Overview

### 1.1 Problem Statement

When a new movie releases or a podcast episode drops, audiences, studios, marketers, and media outlets all want to know the same thing: **what do people actually think about it?**

Traditional review aggregators (Rotten Tomatoes, IMDb, Apple Podcasts ratings) are slow — they depend on professional critics or accumulated user ratings, often days or weeks after release. Meanwhile, the real-time, unfiltered pulse of audience reaction lives on social media, specifically Twitter/X, where millions share instant reactions within hours.

However, raw social media data is noisy. It is polluted by bots, promotional spam, hashtag hijackers piggybacking on trending topics, and content in dozens of languages. Extracting a genuine, reliable sentiment signal from this noise is a non-trivial problem.

### 1.2 Product Vision

**Buzz Analyzer** is an AI-powered tool that scans Twitter/X for real-time public reaction to any **movie, podcast, or general topic** and produces a structured, reliable sentiment report — essentially an **instant crowd-sourced review** derived from social media.

The product goes beyond simple keyword counting. It employs a multi-stage pipeline that fetches tweets, optionally filters by geographic region, removes bot and spam content, uses a large language model to filter irrelevant posts and classify sentiment (in any language), segments opinions by audience type, and generates a comprehensive, human-readable review.

### 1.3 Content Types

The system supports three content types, each tuning the search, analysis, and reporting to the domain:

| Content Type | Description | Key Differences |
|---|---|---|
| **Movie** | Feature films, theatrical releases, OTT premieres | Default mode. Critics bucket maps to film critics. |
| **Podcast** | Podcast series and individual episodes (Spotify, Podme, Apple Podcasts, etc.) | Supports optional episode-level tracking. Critics bucket maps to podcast reviewers. |
| **General** | Any topic, brand, event, or product | Fully generic analysis without domain-specific language. |

### 1.4 Target Users

| User Persona | Use Case |
|---|---|
| **Movie studios / distributors** | Gauge opening-weekend reception in real time to inform marketing spend and distribution decisions |
| **Podcast producers / networks** | Measure listener reaction to new episodes, identify what resonates |
| **Entertainment journalists** | Quickly assess audience consensus for reporting, without manually reading thousands of tweets |
| **Casual consumers** | Get an honest, crowd-sourced "should I watch/listen?" answer |
| **Social media analysts** | Study public sentiment trends around cultural events |
| **Marketing agencies** | Measure campaign effectiveness by comparing influencer vs. audience reaction |
| **Regional distributors** | Understand reception in specific countries using geo-filtering |

---

## 2. Goals and Success Metrics

### 2.1 Product Goals

1. **Accuracy** — Produce sentiment ratings that align with eventual aggregated critic/audience scores (e.g., within 1 star of Rotten Tomatoes audience score equivalent).
2. **Signal Quality** — Remove at least 90% of bot, spam, and off-topic content before analysis.
3. **Speed** — Deliver a complete report within 60 seconds for a 100-tweet analysis.
4. **Multilingual Coverage** — Accurately analyze tweets in English, Hindi, Telugu, Tamil, Hinglish, Norwegian, and other languages with no configuration change.
5. **Audience Segmentation** — Provide distinct sentiment signals from professional critics, influencers, and the general public.
6. **Content Flexibility** — Support movies, podcasts, and general topics through a single unified pipeline.
7. **Geographic Insight** — Provide location-based breakdown and optional filtering for regional releases.

### 2.2 Key Performance Indicators (KPIs)

| KPI | Target | Measurement |
|---|---|---|
| Bot/spam removal rate | > 90% of identifiable spam | Manual audit of flagged vs. unflagged samples |
| Off-topic tweet detection | > 85% precision | Compare LLM relevance labels against human-annotated sample |
| Sentiment classification accuracy | > 80% agreement with human labels | Blind annotation comparison on 200+ tweet sample |
| End-to-end latency (100 tweets) | < 60 seconds | Timed pipeline execution |
| User-perceived rating accuracy | Within 1.0 star of aggregated audience score | Post-hoc comparison across 20+ titles |
| Geo-resolution rate | > 30% of tweets resolve to a country | Measured across diverse datasets |

---

## 3. User Experience

### 3.1 User Input

The system accepts the following inputs from the end user:

| Input | Required | Method | Description |
|---|---|---|---|
| **Content type** | No | Interactive prompt or CLI `-t` flag | `movie`, `podcast`, or `general`. Defaults to `movie`. |
| **Topic name** | Yes | Interactive prompt or CLI argument | The primary search term (e.g., "Pushpa 2", "The Joe Rogan Experience") |
| **Episode** | No | Interactive prompt or CLI `--episode` | For podcasts: episode name or number (e.g., "Ep 2045", "The AI Episode") |
| **Additional keywords** | No | Interactive prompt or CLI `-k` flag | Alternate names, short forms, or hashtags. Combined with the topic name using OR logic. |
| **Number of tweets** | No | Interactive prompt or CLI `-n` flag | How many tweets to fetch and analyze. Defaults to 100. |
| **Country filter** | No | Interactive prompt or CLI `--country` flag | ISO country codes (e.g., `IN US GB NO`). If specified, only tweets from these countries are analyzed. |

The system supports two interaction modes:

- **Interactive mode** — Run with no arguments; the system prompts the user step by step.
- **CLI mode** — Pass all arguments on the command line for scripting and automation.

### 3.2 What the User Does NOT Configure

The following are managed internally by the product team and are invisible to the end user:

- **Critic accounts list** — A curated, backend-maintained roster of professional critics' Twitter handles (stored in `critics.txt`). Updated by the operations team.
- **Influencer detection thresholds** — Algorithmic criteria for classifying influencer accounts.
- **Spam detection rules and thresholds** — Bot/spam heuristic weights and score cutoffs.
- **LLM model selection and prompts** — The AI model used for analysis and the prompt engineering behind it.
- **API credentials** — Twitter and Groq API keys, configured via environment variables.
- **Geo-resolution database** — The country/city matching patterns used for location resolution.

### 3.3 Output

The system produces a structured review report containing:

1. **Content header** — Content type and topic name (e.g., "MOVIE REVIEW: PUSHPA 2" or "PODCAST REVIEW: THE JOE ROGAN EXPERIENCE — EPISODE: EP 2045")
2. **Overall rating** (1-5 scale) with a label ("Highly Recommended!", "Worth It", "Mixed Reviews", "Below Average", "Skip It")
3. **Sentiment breakdown** — Percentage of positive, negative, neutral, and mixed tweets
4. **Category breakdown** — Separate sentiment analysis for:
   - Professional critics
   - Social media influencers
   - General audience
5. **Geographic breakdown** — Distribution of tweets by country (when geo data is available)
6. **Verdict** — A natural-language summary paragraph
7. **Top positive tweets** — The 5 most positive reactions, with AI-generated reasoning
8. **Top negative tweets** — The 5 most negative reactions, with AI-generated reasoning
9. **Pipeline transparency stats** — How many tweets were fetched, geographic distribution, spam removal, off-topic removal, and classification distribution

Output format options:
- **Color-coded terminal report** (default) — For human consumption
- **Structured JSON** (`--json` flag) — For programmatic consumption, dashboards, or downstream integrations

---

## 4. System Architecture

### 4.1 Pipeline Overview

The system processes tweets through a seven-stage sequential pipeline:

```
[Stage 1]          [Stage 2]         [Stage 3]          [Stage 4]            [Stage 5]           [Stage 6]        [Stage 7]
 Fetch Tweets  -->  Geo Tag/    -->  Filter Spam  -->  AI Analysis    -->  Classify Authors --> Generate    -->  Export
 (Twitter API)     Filter            (Rule-based)      (Qwen via Groq)     (Rule + Config)     Review           (JSON + CSV)
                   (Profile loc.)
```

Each stage narrows the dataset and enriches it:

| Stage | Input | Output | Data Reduction |
|---|---|---|---|
| 1. Fetch | Search query | Raw tweets + author profiles (incl. location) | None (collection) |
| 2. Geo Tag/Filter | Raw tweets | Geo-tagged tweets; optionally filtered to target countries | 0% (tag only) or variable (with country filter) |
| 3. Filter Spam | Geo-tagged tweets | Clean tweets | ~10-25% removed |
| 4. AI Analysis | Clean tweets | Relevant tweets with sentiment | ~5-15% removed |
| 5. Classify | Relevant tweets | Bucketed tweets (critic/influencer/audience) | None (categorization) |
| 6. Review | Bucketed + analyzed tweets | Final report with geo breakdown | Aggregation |
| 7. Export | Review + all pipeline data | JSON file + CSV row | Persistence |

### 4.2 Stage 1 — Tweet Collection

**Module:** `twitter_client.py`
**External dependency:** Twitter/X API v2 (via Tweepy)

Responsibilities:
- Search recent tweets (last 7 days) matching the topic name and optional keywords using OR logic
- Exclude retweets at the API level to avoid duplicate sentiment signals
- Sort results by relevancy (Twitter's own ranking)
- Fetch **author profile data** alongside each tweet, including: username, follower count, following count, total tweet count, account creation date, verification status, presence of bio, profile image status, and **self-reported location**
- Paginate automatically to collect the requested number of tweets (up to API limits)
- Handle rate limiting gracefully by waiting when limits are hit

**Data collected per tweet:**

| Field | Source | Used By |
|---|---|---|
| Tweet ID | Tweet object | Deduplication |
| Tweet text | Tweet object | Stages 3, 4 |
| Created at | Tweet object | Potential temporal analysis |
| Public metrics (likes, retweets, replies) | Tweet object | Engagement weighting |
| Author ID | Tweet object | Behavioral analysis |
| Author username | User expansion | Critic matching |
| Author followers / following | User expansion | Influencer detection, spam scoring |
| Author account age | User expansion | Spam scoring |
| Author verification status | User expansion | Influencer detection |
| Author has bio | User expansion | Spam scoring |
| Author has profile image | User expansion | Spam scoring |
| Author tweet count | User expansion | Spam scoring |
| Author location | User expansion | Geographic resolution |

### 4.3 Stage 2 — Geographic Tagging and Filtering

**Module:** `geo_filter.py`
**External dependencies:** None (pattern-matching against built-in country database)

This stage resolves each tweet author's self-reported profile location to a country using a layered matching approach:

**How location resolution works:**

1. The user's profile `location` field is a free-text string (e.g., "Mumbai, India", "NYC", "Norge 🇳🇴")
2. The system matches this against a database of patterns per country, including:
   - Country names in English and native languages (e.g., "Norway", "Norge")
   - Major city names (e.g., "Mumbai", "Oslo", "Tromsø")
   - ISO-style abbreviations (e.g., "US", "UK")
   - Country flag emojis (e.g., 🇮🇳, 🇺🇸)
3. Joke/fictional locations ("Earth", "Hogwarts", "The Internet") are discarded

**Countries with built-in support:** India, United States, United Kingdom, Norway, Sweden, Denmark, Germany, France, Canada, Australia, UAE, Pakistan, Bangladesh, Netherlands, Japan, Brazil, Nigeria, South Africa, Singapore, Finland.

**Geographic filtering (optional):**
When the user specifies `--country IN US` (for example), only tweets from authors whose location resolves to those countries are kept. All others are discarded before further analysis.

**When no country filter is specified:**
All tweets proceed through the pipeline, but each tweet is still tagged with its resolved country. The final report includes a geographic distribution showing the top countries.

**Limitations:**
- Only ~30-50% of Twitter users have a meaningful location in their profile
- Self-reported locations can be inaccurate or outdated
- The system cannot detect exact coordinates; it works at the country/city level only
- Users with non-matching locations (small towns, abbreviations not in database) will be "unknown"

### 4.4 Stage 3 — Bot and Spam Filtering

**Module:** `tweet_filter.py`
**External dependencies:** None (rule-based)

Each tweet is assigned a **spam score (0-100)** based on a weighted combination of signals across three categories:

**Account-level signals:**

| Signal | Condition | Score |
|---|---|---|
| Very low followers | < 5 followers | +20 |
| Low followers | < 20 followers | +10 |
| Suspicious follow ratio | Following/followers > 50 | +20 |
| High follow ratio | Following/followers > 10 | +10 |
| No bio | Empty description | +10 |
| Default profile image | No custom avatar | +10 |
| Very new account | < 30 days old | +25 |
| New account | < 90 days old | +10 |
| Bot-like username | Ends with 6+ digits | +15 |
| Volume anomaly | 10K+ tweets but < 50 followers | +15 |

**Tweet content signals:**

| Signal | Condition | Score |
|---|---|---|
| Excessive hashtags | > 5 hashtags | +20 |
| Many hashtags | > 3 hashtags | +8 |
| Multiple URLs | > 2 URLs | +15 |
| Excessive mentions | > 4 @mentions | +15 |
| Thin content | < 10 chars after removing URLs/hashtags/mentions | +15 |
| ALL CAPS | Entire text is uppercase | +10 |
| Promotional language | Matches patterns: "follow me", "check out my link", "use code", "DM me for", giveaway/prize language | +20 |

**Behavioral signals:**

| Signal | Condition | Score |
|---|---|---|
| Author flooding | Same author appears 3+ times in results | +5 per occurrence (max +25) |
| Near-duplicate text | > 85% text similarity with another tweet in the set | +25 |

Tweets with a spam score at or above the **threshold (default: 60)** are flagged and removed. The threshold is configurable for tuning.

**Design decision — Why rule-based, not AI?**
Bot detection is well-suited to deterministic rules: the signals are numeric and binary (follower count, account age, hashtag count). Rules are fast, free (no API calls), transparent (reasons are logged), and consistent. AI would add latency and cost for marginal improvement in this specific stage.

### 4.5 Stage 4 — AI-Powered Relevance Filtering and Sentiment Analysis

**Module:** `llm_analyzer.py`
**External dependency:** Groq API (running Qwen3-32B)

This is the core intelligence layer. It performs two tasks in a single LLM call per batch. The system prompt is dynamically tailored to the content type (movie, podcast, or general topic).

**Task 1: Relevance filtering**
Determines whether each tweet is genuinely about the topic or merely hijacking a trending hashtag. Examples of irrelevant tweets that get filtered:
- "Buy my crypto course now! #Pushpa2 #Trending" — promotional, unrelated
- "Good morning everyone, have a great day #Pushpa2 #Blessed" — generic, unrelated
- "Follow my channel for gameplay videos #Pushpa2 #Gaming" — spam

**Task 2: Sentiment classification**
For each relevant tweet, classifies sentiment toward the topic as:
- **Positive** — Praise, excitement, recommendation
- **Negative** — Criticism, disappointment, warning
- **Neutral** — Factual statement, neither positive nor negative
- **Mixed** — Contains both positive and negative elements

Additionally captures:
- **Confidence level** (high/medium/low) — How sure the AI is about its classification
- **Reasoning** (one sentence) — Brief explanation of why it classified the tweet that way

**Why an LLM instead of keyword matching or VADER?**
- **Multilingual:** Understands Hindi ("kya bakwas movie thi"), Telugu, Tamil, Hinglish ("first half was paisa vasool yaar"), Norwegian ("den var helt rå"), and code-switching — no language-specific word lists needed
- **Sarcasm detection:** "Wow what a masterpiece, I fell asleep in 10 mins" is correctly identified as negative
- **Contextual relevance:** Can distinguish "I loved the Pushpa 2 interval block" (relevant) from "Pushpa 2 trending, anyway here's my crypto tip" (irrelevant)
- **Content-type aware:** The prompt adapts to whether it's analyzing a movie, podcast episode, or general topic
- **No training required:** Works out of the box via prompt engineering

**Batching strategy:**
- Tweets are sent in batches of 25 per API call
- Each batch uses a structured prompt that returns a JSON array
- Batching minimizes API calls while keeping per-request payload within token limits

**Error handling:**
- Up to 3 retries per batch with exponential backoff
- Robust JSON parsing that handles markdown fences, thinking text preambles, and partial responses
- If a batch fails after all retries, falls back to marking all tweets as relevant + neutral (conservative — prefers false positives over data loss)

### 4.6 Stage 5 — Author Classification

**Module:** `tweet_classifier.py`
**External dependencies:** None

Classifies each tweet's author into one of three categories:

**Critics (configuration-driven)**
- Matched by Twitter username against a curated list maintained in `critics.txt`
- This list is managed by the operations/editorial team and can include both movie and podcast critics
- Matching is case-insensitive and tolerant of `@` prefix

**Influencers (algorithm-driven)**
An author is classified as an influencer if any of the following conditions are met:
- Follower count >= 10,000
- Verified account with >= 5,000 followers
- Follower-to-following ratio >= 3.0 with >= 5,000 followers

**General Audience (default)**
All authors not matching the above two categories.

**Why this segmentation matters:**
A movie may be loved by the general audience but panned by critics (or vice versa). A podcast episode might resonate with core listeners but not with casual ones. Showing these perspectives separately gives a more nuanced and useful review.

### 4.7 Stage 6 — Review Generation

**Module:** `review_generator.py`
**External dependencies:** None

Aggregates the per-tweet AI analysis into a structured review. The report header and verdict language adapt dynamically to the content type.

**Rating scale:**

| Positive Tweet % | Rating | Label |
|---|---|---|
| 80-100% | 5.0 / 5.0 | Highly Recommended! |
| 60-79% | 4.0 / 5.0 | Worth It |
| 45-59% | 3.0 / 5.0 | Mixed Reviews |
| 25-44% | 2.0 / 5.0 | Below Average |
| 0-24% | 1.0 / 5.0 | Skip It |

**Verdict generation:**
A natural-language paragraph is generated based on the sentiment distribution, using template-driven logic that varies tone and detail based on the data. Separate mini-verdicts are generated per category (critics, influencers, audience).

**Geographic section:**
When geo data is available, the report includes a geographic breakdown showing the distribution of tweets by country.

**Highlights:**
The 5 most positive and 5 most negative tweets are surfaced with the AI's reasoning, giving qualitative color to the quantitative scores.

### 4.8 Stage 7 — Data Export

**Module:** `exporter.py`
**External dependencies:** None

Every run automatically persists its results to the `runs/` directory in two formats:

**JSON export (one file per run):**
- Filename pattern: `{topic}_{timestamp}.json`
- Contains the full run snapshot: metadata (timestamp, content type, query), all pipeline stage statistics (geo, spam, relevance, classification), the complete review object, and every relevant tweet with its sentiment, confidence, AI reasoning, geo tag, and author category
- Structured for easy import into a SQL database for dashboards (e.g., Streamlit) or further analysis

**CSV summary (one row per run, appended):**
- Single file: `runs/summary.csv`
- One row per run with key metrics: topic, content type, tweet counts at each stage, sentiment percentages, rating, and a truncated verdict
- Useful for quick cross-title comparisons in a spreadsheet

---

## 5. Technical Requirements

### 5.1 External Service Dependencies

| Service | Purpose | Tier Required | Rate Limits |
|---|---|---|---|
| **Twitter/X API v2** | Tweet search + user data | Free tier (500K reads/month) or Basic ($100/month) | 450 requests/15 min (app-level) |
| **Groq API** | LLM inference (Qwen3-32B) | Free tier available | ~30 requests/minute on free tier |

### 5.2 Python Dependencies

| Package | Version | Purpose |
|---|---|---|
| `tweepy` | >= 4.14.0 | Twitter API v2 client with pagination and rate-limit handling |
| `groq` | >= 0.12.0 | Groq API client for LLM inference |
| `python-dotenv` | >= 1.0.0 | Environment variable management from `.env` files |
| `colorama` | >= 0.4.6 | Cross-platform terminal color output |

### 5.3 Configuration

| Configuration | Location | Managed By |
|---|---|---|
| Twitter Bearer Token | `.env` file (`TWITTER_BEARER_TOKEN`) | Ops/Engineering |
| Groq API Key | `.env` file (`GROQ_API_KEY`) | Ops/Engineering |
| Critic usernames | `critics.txt` | Editorial/Product team |
| Spam threshold, influencer thresholds | Source code constants | Engineering |
| Geo-resolution patterns | `geo_filter.py` `COUNTRY_DATA` constant | Engineering |

### 5.4 System Requirements

- Python 3.10+
- Internet connectivity (Twitter API + Groq API)
- Terminal with color support (for formatted output; JSON mode works without)

---

## 6. Data Flow Diagram

```
User Input (content type, topic name, episode, keywords, country filter)
        |
        v
+-------------------+
| Twitter API v2    |  --> Fetches N tweets + author profile data (incl. location)
+-------------------+      Filters: English, no retweets, sorted by relevancy
        |
        | Raw tweets (N)
        v
+-------------------+
| Geo Tag/Filter    |  --> Resolves author locations to countries
| (geo_filter.py)   |      Optionally keeps only tweets from target countries
+-------------------+
        |
        | Geo-tagged tweets (N or filtered subset)
        v
+-------------------+
| Spam/Bot Filter   |  --> Rule-based scoring (0-100 per tweet)
| (tweet_filter.py) |      Removes: bots, spam, duplicates, promoters
+-------------------+
        |
        | Clean tweets (N - spam)
        v
+-------------------+
| AI Analyzer       |  --> Qwen3-32B via Groq (batches of 25)
| (llm_analyzer.py) |      Content-type-aware prompts
+-------------------+      Determines: relevance + sentiment per tweet
        |
        | Relevant tweets with sentiment
        v
+---------------------+
| Author Classifier   |  --> Critics (config list), Influencers (algorithm),
| (tweet_classifier)  |      General Audience (default)
+---------------------+
        |
        | Categorized + analyzed tweets
        v
+---------------------+
| Review Generator    |  --> Aggregates per-category and overall
| (review_generator)  |      Includes geo distribution
+---------------------+      Produces: rating, breakdown, verdict, highlights
        |
        v
+---------------------+
| Exporter            |  --> Saves full run to runs/{topic}_{timestamp}.json
| (exporter.py)       |      Appends summary row to runs/summary.csv
+---------------------+
        |
        v
  Final Report (terminal or JSON) + Saved Data Files
```

---

## 7. Podcast-Specific Behavior

When `--type podcast` is selected, the system adjusts its behavior:

### 7.1 Episode-Level Tracking

Podcasts often have ongoing series where each episode generates distinct reactions. The system supports an optional `--episode` parameter that:

- Adds the episode name/number to the search query (OR'd with the series name) to improve tweet relevance
- Displays the episode in the report header (e.g., "PODCAST REVIEW: THE JOE ROGAN EXPERIENCE — EPISODE: EP 2045")
- Allows the same series to be analyzed multiple times for different episodes

### 7.2 LLM Prompt Adaptation

The AI system prompt is modified so the LLM understands it's analyzing reactions to a podcast (not a movie). This changes:
- Relevance criteria: "Is this tweet about the podcast?" instead of "Is this tweet about the movie?"
- Sentiment target: "Sentiment toward the podcast" instead of "toward the movie"

### 7.3 Report Labels

- Report header: "PODCAST REVIEW" instead of "MOVIE REVIEW"
- Verdict language: Uses "this podcast" instead of "this film"
- Category label: "Critics" instead of "Movie Critics" (works for any domain)

### 7.4 Critic Configuration

The same `critics.txt` file is used for all content types. Podcast reviewers' handles can be added alongside movie critics. The system does not distinguish between "movie critics" and "podcast critics" — it simply matches usernames.

---

## 8. Geographic Filtering

### 8.1 Use Cases

| Scenario | Country Filter | Rationale |
|---|---|---|
| Bollywood movie (India-only release) | `--country IN` | Only Indian audience reaction matters |
| Hollywood blockbuster | No filter | Worldwide release, global reaction wanted |
| Norwegian podcast | `--country NO SE DK` | Scandinavian release, Nordic audience focus |
| Multi-country release | `--country IN US GB` | Specific markets of interest |

### 8.2 Methodology

The system uses a **profile-location heuristic** approach:

1. Twitter's native geo-tagging covers only ~1-2% of tweets (most users disable it), so GPS-based filtering is impractical.
2. Instead, the system parses the user's **self-reported profile location** field against a database of ~300+ patterns covering 20 countries.
3. Matching is case-insensitive and supports country names (in English and native language), major city names, abbreviations, and flag emojis.
4. ~30-50% of users have a resolvable location; the rest are "unknown."

### 8.3 Behavior When Filtering Is Active

- Tweets from unknown/unresolvable locations are **excluded** when a country filter is active. This is a deliberate design choice: it's better to have fewer but geographically confident tweets than to include unknowns that might be from any country.
- The geo distribution report shows how many tweets were resolved vs. unknown, helping the user gauge data quality.

---

## 9. Assumptions and Constraints

### 9.1 Assumptions

1. **Twitter as primary data source** — Twitter/X is the primary platform where real-time reactions are shared publicly. The product does not currently analyze other platforms (Reddit, Instagram, YouTube comments, Spotify reviews, etc.).
2. **Recency window** — The Twitter API v2 free/basic tier limits searches to the **last 7 days**. This product is designed for release-window analysis, not historical retrospectives.
3. **English search, multilingual analysis** — The Twitter search query uses `lang:en` by default, but the AI analysis layer understands and correctly classifies tweets in any language that appears in the results (many non-English tweets are tagged as English by Twitter).
4. **Critic list completeness** — The quality of the "critics" bucket depends on the completeness of the maintained critic list. An unknown critic will be classified as an influencer or audience member.
5. **Groq availability** — The product depends on Groq's inference API being available. A conservative fallback (mark all as relevant + neutral) ensures the pipeline does not fail completely if Groq is down.
6. **Location accuracy** — Self-reported Twitter profile locations may be inaccurate, outdated, or fictional. Geo-filtering is best-effort, not authoritative.

### 9.2 Constraints

1. **Twitter API rate limits** — Free tier allows 450 search requests per 15-minute window. The client handles this with automatic rate-limit waiting, but very high-volume usage may experience delays.
2. **Groq free tier limits** — The free tier has request-per-minute limits (~30 RPM). A 100-tweet analysis requires 4 batches and completes comfortably; a 500-tweet analysis requires 20 batches and may hit rate limits.
3. **Geo-resolution coverage** — Only ~30-50% of Twitter users have a resolvable location. When using country filters, expect significant data reduction. Compensate by fetching more tweets initially.
4. **7-day search window** — Cannot analyze content released more than a week ago on the free/basic API tier. Academic Research tier (if obtainable) extends this to the full archive.

---

## 10. Future Roadmap

The following capabilities are identified for future iterations but are explicitly **out of scope** for v2.0:

### 10.1 Phase 3 — Enhanced Analysis

| Feature | Description | Rationale |
|---|---|---|
| **Aspect-based sentiment** | Break down sentiment by aspects: acting, story, music, direction (movies) or host, guests, topics, audio quality (podcasts) | Overall sentiment hides nuance |
| **Temporal sentiment tracking** | Track how sentiment changes over time (e.g., hour-by-hour on opening day) | Detects if initial excitement fades or builds |
| **Engagement-weighted scoring** | Weight tweets by likes/retweets — a tweet with 10K likes should matter more than one with 2 | Prevents low-engagement tweets from skewing the score |

### 10.2 Phase 4 — Multi-Platform and Scale

| Feature | Description | Rationale |
|---|---|---|
| **Reddit integration** | Analyze subreddit threads for movies and podcasts | Reddit discussions are longer and more detailed than tweets |
| **YouTube comment analysis** | Analyze comments on trailers and review videos | Massive volume, highly relevant audience |
| **Spotify/Apple reviews** | For podcasts: pull ratings and review text directly from podcast platforms | First-party data, high signal |
| **Web dashboard** | Browser-based UI with charts, historical trends, and comparison views | Enables non-technical users and team-wide access |

### 10.3 Phase 5 — Intelligence

| Feature | Description | Rationale |
|---|---|---|
| **Predictive correlation** | Correlate sentiment with box office numbers (movies) or download charts (podcasts) | Business value for studios and producers |
| **Comparison mode** | Compare two titles side by side (e.g., "Pushpa 2" vs. "Pushpa 1") | Useful for franchise analysis and competitive benchmarking |
| **LLM-generated summary** | Have the AI write a nuanced, paragraph-form review synthesizing all the tweet data | More natural and publishable output |
| **Alerting** | Notify stakeholders when sentiment crosses a threshold (e.g., sudden negativity spike) | Real-time monitoring for PR/crisis response |

---

## 11. Appendix

### 11.1 Project Structure

```
share_buzzaar/
├── main.py                 # CLI entry point and pipeline orchestrator
├── twitter_client.py       # Twitter API v2 wrapper (Stage 1)
├── geo_filter.py           # Geographic location resolution and filtering (Stage 2)
├── tweet_filter.py         # Rule-based bot/spam detection (Stage 3)
├── llm_analyzer.py         # Qwen via Groq — relevance + sentiment (Stage 4)
├── tweet_classifier.py     # Author categorization (Stage 5)
├── review_generator.py     # Report generation and formatting (Stage 6)
├── exporter.py             # JSON + CSV export after each run (Stage 7)
├── runs/                   # Auto-generated run data (JSON per run + summary CSV)
├── critics.txt             # Curated list of critic Twitter handles
├── requirements.txt        # Python package dependencies
├── .env.example            # Template for API credentials
├── README.md               # Setup and usage instructions
└── PRD.md                  # This document
```

### 11.2 Example Usage

```bash
# Interactive mode (prompts for everything)
python main.py

# Movie analysis
python main.py "Pushpa 2" -t movie -k "Pushpa2" "#Pushpa2TheRule" -n 150

# Podcast episode analysis
python main.py "The Joe Rogan Experience" -t podcast --episode "Ep 2045" -n 200

# Movie with geo-filtering (India only)
python main.py "Dhurandhar" -t movie --country IN -n 300

# Norwegian podcast, Scandinavian audience
python main.py "Podme Original" -t podcast --country NO SE DK

# General topic
python main.py "iPhone 17" -t general -n 500

# JSON output for programmatic consumption
python main.py "Avengers: Doomsday" --json

# With stricter spam filtering
python main.py "Dhurandhar" --spam-threshold 40
```

### 11.3 Example Output

```
------------------------------------------------------------
  GEOGRAPHIC DISTRIBUTION
------------------------------------------------------------
  Total tweets         : 150
  Location resolved    : 68 (45.3%)
  Location unknown     : 82

  Top countries:
    India               :   42  (28.0%)
    United States       :   12  (8.0%)
    United Kingdom      :    8  (5.3%)
    UAE                 :    6  (4.0%)
------------------------------------------------------------

------------------------------------------------------------
  TWEET QUALITY FILTER RESULTS
------------------------------------------------------------
  Total tweets fetched : 150
  Clean tweets kept    : 127
  Flagged as spam/bot  : 23 (15.3%)
  Avg spam score       : 34.2/100
------------------------------------------------------------

------------------------------------------------------------
  AI RELEVANCE FILTER (Qwen)
------------------------------------------------------------
  Total tweets analyzed : 127
  Relevant to movie     : 112
  Off-topic removed     : 15 (11.8%)
------------------------------------------------------------

------------------------------------------------------------
  TWEET CLASSIFICATION
------------------------------------------------------------
  Total tweets       : 112
  Critics            :    5  (4.5%)
  Influencers        :   12  (10.7%)
  General Audience   :   95  (84.8%)
------------------------------------------------------------

============================================================
  MOVIE REVIEW: PUSHPA 2
============================================================

  Tweets Analyzed : 112
  Overall Rating  : 4.0/5.0 - Worth It

  Overall Sentiment Breakdown:
    Positive : 65.2%
    Negative : 18.8%
    Neutral  : 12.5%
    Mixed    : 3.6%

============================================================
  BREAKDOWN BY CATEGORY
============================================================

  [CRITICS]  (5 tweets)
    Positive: 40.0%  |  Negative: 40.0%  |  Neutral: 20.0%
    Rating: 2.0/5.0 - Below Average
    Critics are mixed — 40% positive, 40% negative.

  [INFLUENCERS]  (12 tweets)
    Positive: 75.0%  |  Negative: 8.3%  |  Neutral: 16.7%
    Rating: 4.0/5.0 - Worth It
    Influencers are buzzing positively — 75% positive.

  [GENERAL AUDIENCE]  (95 tweets)
    Positive: 65.3%  |  Negative: 18.9%  |  Neutral: 11.6%
    Rating: 4.0/5.0 - Worth It
    The general audience loves it — 65% positive from 95 tweets.

============================================================
  GEOGRAPHIC BREAKDOWN
============================================================
    India               :   42
    United States       :   12
    United Kingdom      :    8
    UAE                 :    6

------------------------------------------------------------
  VERDICT
------------------------------------------------------------
  'Pushpa 2' is getting a generally positive reception.
  65% of tweets are positive while 19% are negative. Most
  people seem to enjoy it, though it hasn't won everyone
  over. Based on 112 tweets analyzed by AI.

------------------------------------------------------------
  TOP POSITIVE TWEETS
------------------------------------------------------------
  1. Pushpa 2 interval block is one of the best mass
     sequences I've seen in years. Allu Arjun is on fire.
     AI: Enthusiastic praise for specific scene and lead actor.
  ...

------------------------------------------------------------
  TOP NEGATIVE TWEETS
------------------------------------------------------------
  1. Second half completely falls apart. 40 minutes of
     unnecessary scenes. Expected much more after the hype.
     AI: Criticism of pacing and unmet expectations.
  ...

============================================================
```

### 11.4 Glossary

| Term | Definition |
|---|---|
| **Content type** | The category of the topic being analyzed: movie, podcast, or general |
| **Topic** | The specific movie, podcast, or subject being analyzed |
| **Hashtag hijacking** | The practice of using a trending hashtag unrelated to your actual content in order to gain visibility |
| **Spam score** | A 0-100 numeric value assigned to each tweet indicating the likelihood it is spam or from a bot account |
| **Relevance filtering** | The AI-driven process of determining whether a tweet is genuinely about the topic being analyzed |
| **Sentiment** | The emotional tone of a tweet toward the topic: positive, negative, neutral, or mixed |
| **Influencer** | A Twitter account with significant reach (10K+ followers or equivalent criteria), auto-detected by the system |
| **Critic** | A professional reviewer whose Twitter handle is maintained in the backend configuration |
| **Geo-resolution** | The process of parsing a user's free-text profile location into a country |
| **Compound score** | An internal numeric sentiment score used for sorting and aggregation |
| **Batch** | A group of 25 tweets sent together to the LLM in a single API call for efficiency |
| **Episode** | A specific installment of a podcast series, used to narrow search and reporting scope |
