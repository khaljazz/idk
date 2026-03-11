# Bookmark Triage Tool

A local Python tool that processes a large bookmark collection and isolates the most useful bookmarks for coding, AI, app building, and automation work.

## What it does

1. **Import** — Reads bookmarks from `.txt` or `.csv` files, deduplicates URLs
2. **Bucket** — Assigns each bookmark to a site bucket (GitHub, YouTube, X, Instagram, docs, web, other)
3. **Classify** — Sends build-related candidates to local Ollama for structured analysis (summary, tags, scores)
4. **Export** — Outputs sorted CSV files for easy review

Only bookmarks likely relevant to coding/AI/building get deep classification. Everything else is stored and exported lightly.

## Requirements

- Python 3.10+
- Ollama installed and running locally (for the classify step)
- No cloud APIs needed
- No external Python packages needed

## Setup

### 1. Install Ollama

Download from [https://ollama.com](https://ollama.com) and install it.

### 2. Pull a model

Open a terminal and run:

```
ollama pull llama3.2
```

You can use a different model — just update the model name in `src/models.py`:

```python
OLLAMA_MODEL = "llama3.2"  # Change this to your preferred model
```

Good options:
- `llama3.2` — fast, good for classification
- `llama3.1` — larger, slightly better quality
- `mistral` — another solid option
- `phi3` — smaller and faster

### 3. Start Ollama

Make sure Ollama is running before the classify step. On Windows it usually runs in the background after install. You can verify with:

```
curl http://localhost:11434/api/tags
```

Or just open a browser to `http://localhost:11434` — you should see "Ollama is running".

## How to run

### Place your bookmarks file

Put your bookmarks file in the `data/input/` folder:

```
bookmark-triage/
  data/
    input/
      bookmarks.txt    ← one URL per line
      bookmarks.csv    ← or CSV with a 'url' column
```

**Text file format** — one URL per line:
```
https://github.com/some/repo
https://www.youtube.com/watch?v=abc123
https://docs.python.org/3/
```

**CSV format** — must have a header row with a column named `url`, `URL`, `href`, or `link`:
```
url,title
https://github.com/some/repo,Some Repo
https://www.youtube.com/watch?v=abc123,Some Video
```

### Run the full pipeline

```
cd bookmark-triage/src
python main.py
```

This runs all four steps: import → bucket → classify → export.

### Run individual steps

```
python main.py import      # Import bookmarks only
python main.py bucket      # Bucket bookmarks only
python main.py classify    # Classify queued bookmarks with Ollama
python main.py export      # Export CSVs only
python main.py status      # Show database status counts
```

This is useful if you want to skip the Ollama step (slow) and just import/bucket/export.

## Where exports are saved

All CSV exports go to `data/exports/`:

| File | Contents |
|------|----------|
| `ai_build_ranked.csv` | Build-related bookmarks sorted by build_score then usefulness_score |
| `instagram_bucket.csv` | All Instagram bookmarks |
| `youtube_bucket.csv` | All YouTube bookmarks |
| `x_non_build.csv` | X/Twitter bookmarks that aren't build-related |
| `other_buckets.csv` | Everything else (web, docs, other) that isn't build-related |

## Database

SQLite database is stored at `data/bookmarks.db`. You can browse it with any SQLite viewer (like DB Browser for SQLite).

Each bookmark has a processing status:
- `imported` — just loaded from file
- `bucketed` — assigned to a site bucket
- `queued` — waiting for Ollama classification
- `processed` — Ollama classification complete
- `side_bucket` — stored but not deeply analyzed
- `error` — something went wrong during classification

## Common errors

**"No .txt or .csv files found"**
→ Place your bookmarks file in `data/input/`

**Ollama connection error during classify**
→ Make sure Ollama is running: `ollama serve` (or check it's running in the background)

**"Could not parse JSON from response"**
→ The model returned bad JSON. The bookmark is marked as `error` and skipped. Try a different model or re-run classify.

**Classify step is slow**
→ Normal for large bookmark lists. Ollama processes one bookmark at a time. Use a smaller/faster model like `phi3` if speed matters more than accuracy.

**Want to start fresh?**
→ Delete `data/bookmarks.db` and re-run. Your input files are not modified.

## Project structure

```
bookmark-triage/
  data/
    bookmarks.db       ← SQLite database (created on first run)
    input/             ← place bookmark files here
    exports/           ← CSV exports are saved here
  src/
    main.py            ← CLI entry point
    models.py          ← constants, config, bucket rules
    db.py              ← database setup and queries
    importer.py        ← read and deduplicate bookmarks
    bucketer.py        ← assign site buckets
    classifier.py      ← Ollama classification
    exporter.py        ← CSV export
    utils.py           ← URL parsing helpers
  README.md
  requirements.txt
```
