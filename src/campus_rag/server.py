"""The web app: one page, one endpoint that answers questions, and the PDF itself."""
import asyncio
import json
import logging
from dataclasses import asdict
from pathlib import Path
from typing import Annotated

import httpx
from fastapi import FastAPI
from fastapi.concurrency import iterate_in_threadpool
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, StringConstraints

from campus_rag.config import DOC_TITLE, PDF

STATIC = Path(__file__).parent / "static"
log = logging.getLogger("uvicorn.error")


class Question(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


def create_app(rag, settings, stopping=lambda: False):
    """stopping() tells a running answer that the program is being closed."""
    # openapi_url=None turns off FastAPI's /docs page, which loads files from the internet
    app = FastAPI(openapi_url=None)
    app.mount("/static", StaticFiles(directory=STATIC))
    one_at_a_time = asyncio.Lock()      # a laptop has room for one answer at a time

    @app.get("/")
    def page():
        return FileResponse(STATIC / "index.html")

    @app.get("/api/info")
    def info():
        return {"model": settings.model, "document": DOC_TITLE, "settings": asdict(settings)}

    @app.get("/document.pdf")
    def document():
        # "inline" shows the PDF in the browser instead of downloading it
        return FileResponse(PDF, media_type="application/pdf", filename=PDF.name, content_disposition_type="inline")

    @app.post("/api/ask")
    async def ask(body: Question):
        async def events():             # one JSON object per line, sent as soon as it exists
            async with one_at_a_time:
                stream = rag.stream(body.question)
                try:
                    # stream() blocks while the model thinks, so it runs in a worker thread
                    async for event in iterate_in_threadpool(stream):
                        yield json.dumps(event) + "\n"
                        if stopping():
                            break
                except Exception as e:
                    log.exception("Could not finish the answer")
                    lost = isinstance(e, httpx.HTTPError)
                    message = "Ollama stopped answering. Check that it is still running, then ask again." if lost else str(e) or repr(e)
                    yield json.dumps({"type": "error", "message": message}) + "\n"
                finally:
                    stream.close()      # also runs when the reader presses Stop, and stops the model

        return StreamingResponse(events(), media_type="application/x-ndjson")

    return app
