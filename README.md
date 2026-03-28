# Buzz Analyzer

Scans Twitter/X for real-time public reaction to any **movie**, **podcast**, or **general topic** and generates an AI-powered sentiment review.

## Features

- **Multi-content support** — Analyze movies, podcast episodes, or any topic
- **AI-powered analysis** — Uses Qwen (via Groq) for relevance filtering and multilingual sentiment classification
- **Bot/spam filtering** — Rule-based detection removes junk before analysis
- **Audience segmentation** — Separate sentiment for critics, influencers, and general audience
- **Geographic filtering** — Filter tweets by country or view location distribution
- **Episode tracking** — For podcasts, track sentiment per episode
- **Multilingual** — Works with English, Hindi, Telugu, Tamil, Hinglish, Norwegian, and more

## Setup

### 1. Get API Keys

**Twitter/X API:**
1. Go to the [X Developer Portal](https://developer.x.com/en/portal/dashboard)
2. Create a project and app (the **Free** tier allows 500K tweets/month read access)
3. Generate a **Bearer Token** from the app's "Keys and tokens" page

**Groq API:**
1. Go to [Groq Console](https://console.groq.com/keys)
2. Create a free API key

### 2. Configure environment

```bash
cp .env.example .env
```

Open `.env` and paste both keys.

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. (Optional) Configure critics

Add known critic Twitter handles to `critics.txt`, one per line:

```
taborfilms
filmcompanion
baaborayan
```

## Usage

### Interactive mode (prompts for everything)

```bash
python main.py
```

### Movie analysis

```bash
python main.py "Pushpa 2" -t movie -k "Pushpa2" "#Pushpa2TheRule" -n 150
```

### Podcast episode analysis

```bash
python main.py "The Joe Rogan Experience" -t podcast --episode "Ep 2045" -n 200
```

### Geographic filtering

```bash
# Only tweets from India
python main.py "Dhurandhar" -t movie --country IN

# Scandinavian audience for a Norwegian podcast
python main.py "Podme Original" -t podcast --country NO SE DK

# Multiple countries
python main.py "Avengers: Doomsday" --country IN US GB
```

### General topic analysis

```bash
python main.py "iPhone 17" -t general -n 500
```

### Other options

```bash
# JSON output (for piping to other tools)
python main.py "Pushpa 2" --json

# Stricter spam filtering
python main.py "Dhurandhar" --spam-threshold 40

# Disable spam filtering entirely
python main.py "Pushpa 2" --no-filter
```

### All CLI flags

| Flag | Short | Description |
|---|---|---|
| `topic` | | Name of the movie, podcast, or topic (positional) |
| `--type` | `-t` | Content type: `movie`, `podcast`, or `general` |
| `--num-tweets` | `-n` | Number of tweets to fetch (default: 100) |
| `--keywords` | `-k` | Additional search keywords |
| `--episode` | | Podcast episode name/number |
| `--country` | | ISO country codes to filter by (e.g., `IN US GB NO`) |
| `--json` | | Output raw JSON instead of formatted report |
| `--no-filter` | | Skip bot/spam filtering |
| `--spam-threshold` | | Spam score cutoff, 0-100 (default: 60) |

## Data Export

Every run automatically saves results to the `runs/` directory:

- **JSON file** — Full data dump with every tweet, its sentiment, geo tag, classification, and the complete review. One file per run, named like `dhurandhar_2026-03-27_14-30-00.json`. These can be loaded into a database for a Streamlit dashboard or further analysis.
- **CSV summary** — One row per run appended to `runs/summary.csv`. Quick way to compare movies side by side in Excel or Google Sheets.

The JSON files are structured for easy database import — each tweet is a flat record with all analysis fields included.

## How It Works

```
Fetch Tweets → Geo Tag/Filter → Filter Spam → AI Analysis → Classify Authors → Generate Review → Export
```

1. **Fetch** — Uses Twitter API v2 to find recent tweets matching the topic, including author profile data and location.
2. **Geo Tag** — Resolves each author's profile location to a country. Optionally filters to target countries only.
3. **Filter Spam** — Rule-based scoring flags bots, spam accounts, and promotional content.
4. **AI Analysis** — Qwen (via Groq) determines relevance and classifies sentiment in any language, with sarcasm detection.
5. **Classify** — Segments authors into critics (from config), influencers (auto-detected), and general audience.
6. **Review** — Aggregates everything into a rated review with category breakdown, geo distribution, verdict, and highlights.
7. **Export** — Saves full results to JSON and appends summary row to CSV.

## Project Structure

```
├── main.py                 # CLI entry point and pipeline orchestrator
├── twitter_client.py       # Twitter API v2 wrapper
├── geo_filter.py           # Geographic location resolution and filtering
├── tweet_filter.py         # Rule-based bot/spam detection
├── llm_analyzer.py         # Qwen via Groq — relevance + sentiment
├── tweet_classifier.py     # Author categorization (critic/influencer/audience)
├── review_generator.py     # Report generation and formatting
├── exporter.py             # JSON + CSV export after each run
├── runs/                   # Auto-generated run data (JSON + summary CSV)
├── critics.txt             # Curated critic Twitter handles
├── requirements.txt        # Python dependencies
├── .env.example            # Template for API credentials
├── PRD.md                  # Product requirements document
└── README.md               # This file
```

## Supported Countries (for geo-filtering)

India, United States, United Kingdom, Norway, Sweden, Denmark, Germany, France, Canada, Australia, UAE, Pakistan, Bangladesh, Netherlands, Japan, Brazil, Nigeria, South Africa, Singapore, Finland.

More countries can be added to the `COUNTRY_DATA` dictionary in `geo_filter.py`.
