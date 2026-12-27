"""Asks the assistant every test question and saves each answer with its label, time and memory.

    uv run python -m evals.run_eval --preset baseline
"""
import argparse
import json
import platform
import subprocess
import threading
import time
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path

import httpx
import psutil

from campus_rag.config import PRESETS, load
from campus_rag.rag import RAG
from evals.scoring import RESULTS, ROOT, auto_label

WARM_UP = "What is this document about?"    # not one of the test questions


def machine():
    """What the numbers were measured on. Nothing here identifies the user."""
    chip = platform.processor() or platform.machine()
    if platform.system() == "Darwin":
        chip = subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
    return {"chip": chip, "ram_gb": round(psutil.virtual_memory().total / 1024**3, 1), "os": platform.platform()}


def loaded_models(ollama):
    """The models Ollama holds in memory now, with their sizes. Empty if it doesn't answer."""
    try:
        return ollama.get("/api/ps").json().get("models") or []
    except (httpx.HTTPError, ValueError):
        return []


def unload_models(ollama):
    """Empty Ollama first, so the cold start is really cold and no other model is counted."""
    for model in loaded_models(ollama):
        ollama.post("/api/generate", json={"model": model["name"], "keep_alive": 0})
    give_up = time.perf_counter() + 10
    while loaded_models(ollama) and time.perf_counter() < give_up:
        time.sleep(0.2)


class MemoryMonitor(threading.Thread):
    """Looks at memory twice a second in the background and keeps the highest value of each number."""

    def __init__(self, ollama):
        super().__init__(daemon=True)
        self.ollama = ollama
        self.stop = threading.Event()
        self.peak = {"python_rss": 0, "ollama_rss": 0, "model_size": 0, "model_size_vram": 0}

    def run(self):
        this_process = psutil.Process()
        while not self.stop.wait(0.5):
            models = loaded_models(self.ollama)
            now = {
                "python_rss": this_process.memory_info().rss,
                "ollama_rss": sum(p.info["memory_info"].rss for p in psutil.process_iter(["name", "memory_info"])
                                  if p.info["memory_info"] and p.info["name"]
                                  and any(n in p.info["name"].lower() for n in ("ollama", "llama-server"))),
                "model_size": sum(m.get("size", 0) for m in models),
                "model_size_vram": sum(m.get("size_vram", 0) for m in models),
            }
            self.peak = {name: max(value, self.peak[name]) for name, value in now.items()}

    def summary(self):
        """Peaks in GB. RSS is the memory the system says a process uses. On Apple Silicon it can miss
        what the GPU (Metal) holds, so the model may look far too small. Ollama reports the model's real
        size in /api/ps, so the total uses whichever of the two is larger."""
        peak = self.peak
        total = peak["python_rss"] + max(peak["ollama_rss"], peak["model_size"])
        return {f"{name}_gb": round(value / 1024**3, 2) for name, value in {**peak, "total": total}.items()}


def pages(sources):
    """All pages the passages cover, best passage first, without repeats."""
    return list(dict.fromkeys(page for source in sources for page in source["pages"]))


def make_row(question, reply, seconds):
    label = auto_label(question, reply["answer"], reply["refused"])
    shown = pages(reply["sources"])
    gold = sorted({e["page"] for e in question["evidence"]})
    answerable = question["difficulty"] != "not_in_document"
    return {
        **{key: question[key] for key in ("id", "difficulty", "question", "gold_answer")},
        "answer": reply["answer"],
        "auto_label": label,
        "final_label": label,       # evals.report puts the reviewer's label here
        "review_note": "",
        "seconds": round(seconds, 2),
        **{key: reply["stats"][key] for key in ("first_token_s", "retrieval_s", "prompt_tokens", "output_tokens")},
        "gold_pages": gold,
        "retrieved_pages": shown,
        "cited_pages": pages(s for s in reply["sources"] if s["cited"]),
        # A hit means the model was given every page the answer needs.
        "retrieval_hit": set(gold) <= set(shown) if answerable else None,
    }


def main():
    parser = argparse.ArgumentParser(description="Run the test questions through the assistant.")
    parser.add_argument("--preset", choices=PRESETS, required=True)
    parser.add_argument("--questions", type=Path, default=ROOT / "evals" / "questions.json")
    parser.add_argument("--folder", type=Path, default=RESULTS, help="where to save the answers")
    parser.add_argument("--limit", type=int, help="only the first n questions, for a quick try")
    args = parser.parse_args()

    questions = json.loads(args.questions.read_text(encoding="utf-8"))[:args.limit]
    settings = load(args.preset)
    ollama = httpx.Client(base_url=settings.base_url, timeout=30, trust_env=False)
    unload_models(ollama)
    memory = MemoryMonitor(ollama)
    memory.start()
    rag = RAG(settings)

    # The first question also waits for the model to load, so it is timed apart from the test.
    started = time.perf_counter()
    rag.ask(WARM_UP)
    cold_start = time.perf_counter() - started
    print(f"cold start {cold_start:.1f}s, model {settings.model}")

    args.folder.mkdir(parents=True, exist_ok=True)
    output = args.folder / f"{args.preset}.json"
    result = {"preset": args.preset, "settings": asdict(settings), "machine": machine(),
              "cold_start_s": round(cold_start, 2), "rows": []}
    for number, question in enumerate(questions, start=1):
        started = time.perf_counter()
        reply = rag.ask(question["question"])
        row = make_row(question, reply, time.perf_counter() - started)
        result["rows"].append(row)
        result["memory"] = memory.summary()
        result["finished_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
        # Saved after every question, so a crash loses nothing.
        output.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")
        print(f"[{number}/{len(questions)}] {row['id']} {row['difficulty']}: {row['auto_label']} (automatic), "
              f"{row['seconds']:.1f}s, pages shown {row['retrieved_pages']}, needed {row['gold_pages']}", flush=True)

    memory.stop.set()
    rag.close()
    print(f"saved {output}, peak memory {result['memory']['total_gb']} GB")


if __name__ == "__main__":
    main()
