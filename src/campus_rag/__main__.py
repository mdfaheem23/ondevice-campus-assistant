"""The `campus` command.

    campus                      open the assistant in the browser
    campus --ask "question"     answer one question in the terminal
"""
import argparse
import socket
import sys
import threading
import time
import webbrowser

import uvicorn

from campus_rag.config import PRESETS, load
from campus_rag.ollama import ensure_ready, say
from campus_rag.rag import RAG
from campus_rag.server import create_app


def port_in_use(port):
    with socket.socket() as s:
        s.settimeout(1)
        return s.connect_ex(("127.0.0.1", port)) == 0


def ask_once(rag, question):
    *_, done = rag.stream(question)     # the last event holds the whole answer
    cited = [s for s in done["sources"] if s["cited"] and not done["refused"]]
    print(done["answer"])
    print("\nPages used:" if cited else "\nPages checked:")
    for s in cited or done["sources"]:
        print(f"  [{s['n']}] page {s['printed_page']} (PDF page {', '.join(map(str, s['pages']))})")


def serve(rag, settings, port, open_browser):
    app = create_app(rag, settings, stopping=lambda: server.should_exit)    # True after Ctrl+C
    # 127.0.0.1 means only this laptop can open the page
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))

    def announce():
        while not server.started:
            time.sleep(0.1)
        say(f"\nReady: http://127.0.0.1:{port}    (Ctrl+C to stop)")
        if open_browser:
            webbrowser.open(f"http://127.0.0.1:{port}")

    threading.Thread(target=announce, daemon=True).start()
    server.run()


def main():
    parser = argparse.ArgumentParser(prog="campus", description="Ask questions about one document, fully on this laptop.")
    parser.add_argument("--ask", metavar="QUESTION", help="answer one question in the terminal and exit")
    parser.add_argument("--port", type=int, default=8000, help="port for the page (default 8000)")
    parser.add_argument("--no-browser", action="store_true", help="do not open the browser")
    parser.add_argument("--preset", choices=PRESETS, help="a named setup from config.py")
    args = parser.parse_args()

    if not args.ask and port_in_use(args.port):
        sys.exit(f"Port {args.port} is already in use. Try: uv run campus --port {args.port + 1}")

    settings = load(args.preset)
    try:
        ensure_ready(settings)
        rag = RAG(settings)
        try:
            if args.ask:
                ask_once(rag, args.ask)
            else:
                serve(rag, settings, args.port, not args.no_browser)
        finally:
            rag.close()
    except KeyboardInterrupt:
        say("\nStopped.")


if __name__ == "__main__":
    main()
