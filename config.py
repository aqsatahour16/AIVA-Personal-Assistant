from pathlib import Path

# AIVA identity
AGENT_NAME = "AIVA"
TAGLINE = "Be the DIVA, leave the rest to AIVA."

# Local AI models
MODEL = "qwen2.5:7b"
EMBED_MODEL = "nomic-embed-text"
BASE_URL = "http://localhost:11434/v1"
TEMPERATURE = 0.0

# Context control
MAX_TURNS = 6
TOKEN_BUDGET = 12000
MAX_OUTPUT_TOKENS = 600
MAX_TOOL_RESULT_CHARS = 1500
REQUEST_TIMEOUT = 60

# RAG settings
TOP_K = 3
SIMILARITY_THRESHOLD = 0.45

# Project directories
BASE_DIR = Path(__file__).resolve().parent

SOUL_PATH = BASE_DIR / "SOUL.md"
DATA_DIR = BASE_DIR / "data"
DOCS_DIR = BASE_DIR / "docs"
STATE_DIR = BASE_DIR / "state"
REPORTS_DIR = BASE_DIR / "reports"
INDEX_PATH = BASE_DIR / "index.json"

# Human approval settings
REQUIRE_APPROVAL = True

# Interface color palette
ESPRESSO = "#39281F"
MOCHA = "#795548"
TAUPE = "#B69B85"
BEIGE = "#E7D8C9"
IVORY = "#FAF7F2"