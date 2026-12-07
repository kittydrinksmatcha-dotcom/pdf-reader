import fitz  # PyMuPDF


def extract_pdf_text(pdf_bytes: bytes, min_chars_per_page: int = 50) -> list[dict]:
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    pages = []

    for idx, page in enumerate(doc):
        text = page.get_text("text").strip()
        pages.append({
            "page": idx + 1,
            "text": text,
            "needs_ocr": len(text) < min_chars_per_page,
        })

    doc.close()
    return pages


def chunk_pages(pages: list[dict], chunk_size: int = 5000, overlap: int = 300) -> list[dict]:
    chunks = []
    buffer = ""
    start_page = None
    last_page = None

    for p in pages:
        content = p["text"].strip()
        if not content:
            continue

        if start_page is None:
            start_page = p["page"]
        last_page = p["page"]

        segment = f"\n[Page {p['page']}]\n{content}"
        if len(buffer) + len(segment) > chunk_size and buffer:
            chunks.append({
                "pages": f"{start_page}-{last_page}",
                "content": buffer.strip(),
            })
            buffer = buffer[-overlap:] + segment
            start_page = p["page"]
        else:
            buffer += segment

    if buffer.strip():
        chunks.append({
            "pages": f"{start_page}-{last_page}",
            "content": buffer.strip(),
        })

    return chunks