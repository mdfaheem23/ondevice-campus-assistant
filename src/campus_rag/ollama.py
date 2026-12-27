"""Checks that Ollama is running and has the model, before the assistant starts."""
import json
import sys

import httpx

NOT_RUNNING = """
Ollama is not answering at {url}.
Ollama is the free program that runs the language model on this laptop.

1. Install it (once)
     macOS     https://ollama.com/download   or: brew install ollama
     Windows   https://ollama.com/download   or: winget install Ollama.Ollama
     Linux     curl -fsSL https://ollama.com/install.sh | sh

2. Start it
     macOS, Windows   open the Ollama app
     Linux            the installer starts it for you
     or, on any system, run "ollama serve" in another terminal and leave it open

3. Run this command again. It downloads the model for you.
"""


def say(text, end="\n"):
    """Progress goes to stderr, so `campus --ask` prints only the answer to stdout."""
    print(text, end=end, file=sys.stderr, flush=True)


def download(ollama, model):
    say(f"Downloading {model}. This happens only once.")
    shown = ""
    with ollama.stream("POST", "/api/pull", json={"model": model}) as reply:
        for line in reply.iter_lines():      # one JSON object per line
            update = json.loads(line)
            if "error" in update:
                sys.exit(f"\nCould not download {model}: {update['error']}\n"
                         "Check the model name and the internet connection, then run this command again.\n"
                         "A download that was cut off continues where it stopped.")
            total = update.get("total", 0)
            if total > 10_000_000:           # the model itself, not its small settings files
                progress = f"\r  {100 * update.get('completed', 0) // total}% of {total / 1e9:.1f} GB "
                if progress != shown:
                    say(progress, end="")
                    shown = progress
    say("")


def ensure_ready(settings):
    """Returns when the model is loaded. Otherwise stops the program and says what to do."""
    try:
        # trust_env=False ignores proxy settings: these requests must stay on this laptop.
        # No time limit, because the first download can take minutes.
        with httpx.Client(base_url=settings.base_url, timeout=None, trust_env=False) as ollama:
            ollama.get("/api/version", timeout=5).raise_for_status()

            if ollama.post("/api/show", json={"model": settings.model}).status_code == 404:
                download(ollama, settings.model)

            say(f"Loading {settings.model}...")
            # No prompt, so Ollama only loads the model. num_ctx is the same as for
            # real questions; with a different value Ollama would load the model again.
            reply = ollama.post("/api/generate", json={"model": settings.model, "keep_alive": "30m",
                                                       "options": {"num_ctx": settings.num_ctx}})
            if reply.is_error:
                sys.exit(f"Ollama could not load {settings.model}: {reply.text}\n"
                         "If it needs more memory, close other programs and run this command again.")
    except httpx.HTTPError:
        sys.exit(NOT_RUNNING.format(url=settings.base_url))
