import json
from pathlib import Path

import pymupdf
from llama_index.core import Document
from llama_index.core.node_parser import SentenceSplitter

ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = ROOT / "data" / "pdfs"


def load_config(name="baseline"):
    return json.loads((Path(__file__).parent / "configs" / f"{name}.json").read_text())


def load_pages():
    docs = []

    for path in sorted(PDF_PATH.glob("*.pdf")):
        with pymupdf.open(path) as pdf:
            for i, page in enumerate(pdf, 1):
                text = page.get_text().strip()
                if text:
                    docs.append(
                        Document(text=text, metadata={"file": path.name, "page": i})
                    )
    return docs


def chunk(docs, config):
    splitter = SentenceSplitter(
        chunk_size=config["chunk_size"], chunk_overlap=config["chunk_overlap"]
    )

    return splitter.get_nodes_from_documents(docs)


if __name__ == "__main__":
    config = load_config()
    pages = load_pages()
    chunks = chunk(pages, config)

    print("pages: ", len(pages))
    print("chunks: ", len(chunks))
    print(chunks[5].metadata)
    print(chunks[5].text[:300])
