import fitz  # PyMuPDF
from google import genai
from google.genai import types


OCR_PROMPT = """
คุณเป็นเครื่องมือ OCR ความแม่นยำสูงสำหรับเอกสารภาษาไทยและภาษาอังกฤษ
จงถอดข้อความทั้งหมดที่ปรากฏในภาพนี้ให้ครบถ้วนและถูกต้องตามต้นฉบับ:
- รักษาคำศัพท์ภาษาอังกฤษ ตัวเลข ตาราง หรือหัวข้อให้เหมือนต้นฉบับที่สุด
- ระวังสระ วรรณยุกต์ และตัวสะกดภาษาไทยให้ถูกต้อง
- หากมีบางส่วนที่อ่านไม่ออกหรือไม่ชัดเจน ให้ระบุว่า [อ่านไม่ออก] ห้ามแต่งคำขึ้นมาเอง
- ส่งคืนเฉพาะข้อความที่ถอดได้ ไม่ต้องใส่คำเกริ่นนำหรือคำอธิบายเพิ่มเติม
"""


def ocr_pdf_pages(
    pdf_bytes: bytes,
    page_numbers: list[int],
    client: genai.Client,
    model: str = "gemini-3.5-flash-lite",
    dpi: int = 200,
) -> dict[int, str]:
    """
    ทำ OCR เฉพาะหน้าที่ระบุ (1-based page_numbers)
    คืนค่าเป็น dict รูปแบบ {page_number: extracted_text}
    """
    if not page_numbers:
        return {}

    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    ocr_results: dict[int, str] = {}
    zoom = dpi / 72.0
    matrix = fitz.Matrix(zoom, zoom)

    try:
        for page_num in page_numbers:
            if page_num < 1 or page_num > len(doc):
                continue

            page = doc[page_num - 1]
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            img_bytes = pix.tobytes("png")

            response = client.models.generate_content(
                model=model,
                contents=[
                    types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                    OCR_PROMPT,
                ],
            )
            ocr_results[page_num] = (response.text or "").strip()
    finally:
        doc.close()

    return ocr_results
