"""Every setting of the assistant in one place."""
import os
from dataclasses import dataclass, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PDF = ROOT / "data" / "aicte_aids.pdf"
CHUNKS = ROOT / "data" / "chunks"
MODELS = ROOT / ".models"      # embedding models; the default is a temp folder, which a reboot can empty
DOC_TITLE = "AICTE Model Curriculum: B.Tech CSE (AI & Data Science), 2021"

# The model is told to reply with exactly this when the passages don't hold the answer.
REFUSAL = "I can't find that in the document."


@dataclass(frozen=True)
class Settings:
    model: str = "granite4.1:3b"                # Ollama model tag, under 4 billion parameters
    base_url: str = "http://127.0.0.1:11434"    # Ollama on this machine
    retrieval: str = "hybrid"                   # "dense" or "hybrid" (dense + keyword)
    chunk_tokens: int = 512                     # chunk size in tokens
    course_labels: bool = False                 # start every passage with its semester and course name
    prompt: str = "chat"                        # "chat", or "documents" (the format Granite was trained on)
    k: int = 3                                  # passages given to the model
    num_ctx: int = 4096
    max_tokens: int = 400

    @property
    def passages(self):
        """The file in data/chunks/ that these settings search."""
        return CHUNKS / f"{self.chunk_tokens}{'-labelled' if self.course_labels else ''}.json"


# Named setups, so an evaluation run can be repeated exactly. Each step changes one thing.
PRESETS = {
    "baseline": Settings(),
    "labels": Settings(course_labels=True),
    "improved": Settings(course_labels=True, prompt="documents"),
}
DEFAULT_PRESET = "improved"


def load(preset=None):
    """A preset, with optional overrides from the environment."""
    s = PRESETS[preset or os.getenv("CAMPUS_PRESET", DEFAULT_PRESET)]
    return replace(s, model=os.getenv("CAMPUS_MODEL", s.model),
                   base_url=os.getenv("OLLAMA_URL", s.base_url))
