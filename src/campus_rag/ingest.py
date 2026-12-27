"""PDF -> chunks. Only needed if the document or the chunk size changes:

    uv run --group ingest python -m campus_rag.ingest 512

The result is saved in data/chunks/, so running the assistant does not need Docling.
"""
import json
import sys

from docling.chunking import HybridChunker
from docling_core.transforms.chunker.hierarchical_chunker import ChunkingDocSerializer, ChunkingSerializerProvider
from docling_core.transforms.chunker.tokenizer.huggingface import HuggingFaceTokenizer
from docling_core.transforms.serializer.markdown import MarkdownTableSerializer
from docling_core.types.doc import DoclingDocument

from campus_rag.config import CHUNKS, PDF, ROOT
from campus_rag.labels import add_labels

PARSED = ROOT / "data" / "parsed.json"


class MarkdownTables(ChunkingSerializerProvider):
    """Keep tables as Markdown, so a row such as PC203 | 3 | 0 | 0 stays readable."""

    def get_serializer(self, doc):
        return ChunkingDocSerializer(doc=doc, table_serializer=MarkdownTableSerializer())


def parse():
    """Read the PDF with Docling once and keep the result."""
    if not PARSED.exists():
        from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
        from docling.datamodel.base_models import InputFormat
        from docling.datamodel.pipeline_options import PdfPipelineOptions
        from docling.document_converter import DocumentConverter, PdfFormatOption

        opts = PdfPipelineOptions(do_ocr=False, accelerator_options=AcceleratorOptions(device=AcceleratorDevice.CPU))
        converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})
        converter.convert(PDF).document.save_as_json(PARSED)
    return DoclingDocument.load_from_json(PARSED)


def chunk(doc, max_tokens):
    tokenizer = HuggingFaceTokenizer.from_pretrained("BAAI/bge-small-en-v1.5", max_tokens=max_tokens)
    chunker = HybridChunker(tokenizer=tokenizer, serializer_provider=MarkdownTables())
    records = []
    for ch in chunker.chunk(dl_doc=doc):
        pages = sorted({p.page_no for item in ch.meta.doc_items for p in item.prov})
        records.append({"page": pages[0], "pages": pages, "text": ch.text, "embed_text": chunker.contextualize(ch)})
    return records


if __name__ == "__main__":
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 512
    CHUNKS.mkdir(parents=True, exist_ok=True)
    plain = chunk(parse(), size)
    for name, records in ((f"{size}", plain), (f"{size}-labelled", add_labels(plain))):
        (CHUNKS / f"{name}.json").write_text(json.dumps(records, indent=1, ensure_ascii=False), encoding="utf-8")
        print(f"{len(records)} passages -> data/chunks/{name}.json")
