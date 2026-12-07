"""Central settings. Model IDs come from the environment; none are assumed."""
import os
from pathlib import Path
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

ROOT = Path(__file__).parent
DATA = ROOT / "data"
PROCESSED = DATA / "processed"
ANNOT = DATA / "annotations"
RESULTS = ROOT / "results"
CACHE = Path(os.environ.get("FACTINDIC_CACHE", RESULTS / "cache"))  # point at Drive in Colab
PROMPTS = ROOT / "prompts"
LOGS = RESULTS / "logs"
PRED = RESULTS / "predictions"
TABLES = RESULTS / "tables"
PLOTS = RESULTS / "plots"

API_KEY = os.environ.get("GEMINI_API_KEY", "")
GEN_MODEL = os.environ.get("GEMINI_MODEL", "")    # must be set explicitly
EVAL_MODEL = os.environ.get("EVAL_MODEL", "")     # independent evaluator; should differ from GEN_MODEL

SEED = 42
TEMPERATURE = 0.0
TARGET_WORDS = (30, 60)          # provisional; fixed during dev pilot, then frozen
MAX_RETRIES = 3
TIMEOUT_S = 120
PROMPT_VERSION = "v2"            # bump on any prompt change

# Devanagari-script languages only (tokenizer/CMI are script-based). name = XL-Sum config name.
SUPPORTED_LANGS = {"hi": ("hindi", "Hindi"), "mr": ("marathi", "Marathi"), "ne": ("nepali", "Nepali")}
LANGS = [c.strip() for c in os.environ.get("FACTINDIC_LANGS", "hi,mr").split(",") if c.strip()]
XLSUM_REPO = "csebuetnlp/xlsum"  # CC BY-NC-SA 4.0
XLSUM_REVISION = "651dcf16e996d411b12f0bb7b8fc671788f24193"  # published snapshot containing both parquet splits
XLSUM_SPLIT = "test"             # official test split used as the sampling pool
N_ORIGINALS_PER_LANG = 25        # 5 dev + 20 held-out
N_DEV_PER_LANG = 5
ARTICLE_WORDS = (150, 450)       # configurable filter on source article length
CMI_TARGET = (10.0, 40.0)        # provisional target range for code-mixed variants (tune in pilot)
CODEMIX_LEN_RATIO = (0.7, 1.4)   # variant words / original words
CODEMIX_ATTEMPTS = 2
KEY_FACT_SLOTS = 6               # blank key-fact rows per article in annotation template
ROMANIZED_N = 5                 # supplementary Romanized Hinglish examples per language (dev pairs only)
ERROR_CATEGORIES = ["NEGATION_ERROR", "NUMERICAL_ERROR", "TEMPORAL_ERROR", "ENTITY_ERROR", "ATTRIBUTION_ERROR",
                    "RELATIONSHIP_ERROR", "FABRICATED_INFORMATION", "OTHER_UNSUPPORTED_INFORMATION"]  # priority order for overlaps; OMISSION is reported separately
THINKING_BUDGET = int(os.environ["GEMINI_THINKING_BUDGET"]) if os.environ.get("GEMINI_THINKING_BUDGET", "").strip() else None  # e.g. 0 to disable thinking where the model allows it
MIN_INTERVAL_S = float(os.environ.get("GEMINI_MIN_INTERVAL_S", "0") or 0)  # throttle for free-tier rate limits
