"""
Constants, bucket rules, and configuration for the bookmark triage tool.
"""

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "bookmarks.db")
INPUT_DIR = os.path.join(DATA_DIR, "input")
EXPORT_DIR = os.path.join(DATA_DIR, "exports")

# ---------------------------------------------------------------------------
# Ollama settings
# ---------------------------------------------------------------------------
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_MODEL = "llama3.2"  # Change this to whatever model you have pulled

# How many seconds to wait for Ollama to respond per bookmark
OLLAMA_TIMEOUT = 120

# ---------------------------------------------------------------------------
# Processing statuses
# ---------------------------------------------------------------------------
STATUS_IMPORTED = "imported"
STATUS_BUCKETED = "bucketed"
STATUS_QUEUED = "queued"
STATUS_PROCESSED = "processed"
STATUS_SIDE_BUCKET = "side_bucket"
STATUS_ERROR = "error"

# ---------------------------------------------------------------------------
# Site bucket names
# ---------------------------------------------------------------------------
BUCKET_X = "x"
BUCKET_INSTAGRAM = "instagram"
BUCKET_YOUTUBE = "youtube"
BUCKET_GITHUB = "github"
BUCKET_DOCS = "docs"
BUCKET_WEB = "web"
BUCKET_OTHER = "other"

# Domain patterns → bucket mapping (checked in order)
BUCKET_RULES = [
    # X / Twitter
    (["twitter.com", "x.com", "t.co", "nitter.net"], BUCKET_X),
    # Instagram
    (["instagram.com", "www.instagram.com"], BUCKET_INSTAGRAM),
    # YouTube
    (["youtube.com", "www.youtube.com", "youtu.be", "m.youtube.com"], BUCKET_YOUTUBE),
    # GitHub
    (["github.com", "gist.github.com", "raw.githubusercontent.com"], BUCKET_GITHUB),
    # Documentation sites
    ([
        "docs.python.org", "docs.microsoft.com", "learn.microsoft.com",
        "developer.mozilla.org", "devdocs.io", "readthedocs.io",
        "readthedocs.org", "docs.github.com", "docs.docker.com",
        "docs.aws.amazon.com", "cloud.google.com/docs",
        "firebase.google.com/docs", "platform.openai.com/docs",
        "huggingface.co/docs",
    ], BUCKET_DOCS),
]

# Buckets whose bookmarks should be sent to Ollama for deep classification
BUILD_CANDIDATE_BUCKETS = [
    BUCKET_GITHUB,
    BUCKET_DOCS,
    BUCKET_WEB,
    BUCKET_OTHER,
]

# Keywords that hint a bookmark might be build-related (used for pre-filtering)
BUILD_HINT_KEYWORDS = [
    "ai", "llm", "gpt", "openai", "anthropic", "langchain", "agent",
    "automat", "api", "sdk", "framework", "library", "repo", "tool",
    "code", "coding", "program", "develop", "python", "javascript",
    "typescript", "react", "nextjs", "node", "docker", "kubernetes",
    "deploy", "pipeline", "workflow", "model", "fine-tun", "train",
    "inference", "embeddi", "vector", "database", "sql", "nosql",
    "ollama", "huggingface", "transformer", "neural", "machine learn",
    "deep learn", "nlp", "rag", "retrieval", "scrape", "crawl",
    "automate", "n8n", "zapier", "make.com", "supabase", "firebase",
    "vercel", "netlify", "streamlit", "gradio", "fastapi", "flask",
    "django", "tutorial", "guide", "documentation", "starter",
    "template", "boilerplate", "cli", "terminal", "shell", "bash",
    "github", "gitlab", "open source", "opensource",
]

# ---------------------------------------------------------------------------
# Ollama classification prompt
# ---------------------------------------------------------------------------
CLASSIFICATION_PROMPT = """You are a bookmark classifier. Given a URL and its domain, decide if the bookmark is useful for coding, AI, app building, automation, agents, local LLMs, APIs, or developer tools/repos/docs/workflows.

URL: {url}
Domain: {domain}

Respond ONLY with valid JSON matching this exact schema (no extra text):
{{
  "is_build_related": true or false,
  "short_summary": "one sentence max",
  "tags": ["tag1", "tag2"],
  "main_category": "one of: ai, coding, automation, tools, docs, learning, other",
  "sub_category": "more specific label",
  "usefulness_score": 1-10,
  "build_score": 1-10,
  "notes": "optional short note"
}}

Rules:
- is_build_related = true if the link is useful for building software, AI apps, or automation
- usefulness_score: how useful is this link for a developer (1=useless, 10=essential)
- build_score: how directly relevant is this for building/coding projects (1=not at all, 10=critical)
- Keep all text short and lowercase
- Return ONLY the JSON object, nothing else"""

# ---------------------------------------------------------------------------
# Database schema
# ---------------------------------------------------------------------------
CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS bookmarks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    url TEXT UNIQUE NOT NULL,
    domain TEXT,
    site_bucket TEXT,
    source_type TEXT DEFAULT 'unknown',
    status TEXT DEFAULT 'imported',
    is_build_related INTEGER,
    short_summary TEXT,
    tags_json TEXT,
    main_category TEXT,
    sub_category TEXT,
    usefulness_score INTEGER,
    build_score INTEGER,
    notes TEXT,
    created_at TEXT DEFAULT (datetime('now')),
    updated_at TEXT DEFAULT (datetime('now'))
);
"""
