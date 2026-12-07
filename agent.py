import os
import time
from google import genai
from tools.pdf_parser import extract_pdf_text, chunk_pages
from tools.ocr_tool import ocr_pdf_pages


class BilingualPDFSummarizerAgent:
    def __init__(self, model: str = "gemini-3.5-flash-lite", ocr_model: str = "gemini-3.5-flash-lite"):
        api_key = os.getenv("GEMINI_API_KEY")
        self.client = genai.Client(api_key=api_key) if api_key else genai.Client()
        self.model = model
        self.ocr_model = ocr_model

    def _call_llm(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
        )
        return (response.text or "").strip()

    def run(
        self,
        pdf_bytes: bytes,
        output_lang: str = "ภาษาไทย",
        style: str = "สรุปประเด็นสำคัญ (Bullet Points)",
        enable_ocr: bool = True,
    ) -> dict:
        # Step 1: Extract native text per page
        pages = extract_pdf_text(pdf_bytes)
        ocr_needed_pages = [p["page"] for p in pages if p["needs_ocr"]]
        ocr_completed_pages: list[int] = []

        # Step 2: Run OCR Tool only on pages needing OCR
        if enable_ocr and ocr_needed_pages:
            ocr_map = ocr_pdf_pages(
                pdf_bytes=pdf_bytes,
                page_numbers=ocr_needed_pages,
                client=self.client,
                model=self.ocr_model,
                dpi=200,
            )
            for p in pages:
                extracted_ocr = ocr_map.get(p["page"], "").strip()
                if extracted_ocr:
                    # ผสมข้อความเดิม (ถ้ามีบางส่วน) กับผลจาก OCR
                    p["text"] = f"{p['text']}\n{extracted_ocr}".strip() if p["text"] else extracted_ocr
                    p["needs_ocr"] = False
                    ocr_completed_pages.append(p["page"])

        remaining_ocr_pages = [p["page"] for p in pages if p["needs_ocr"]]

        # Step 3: Chunk text
        chunks = chunk_pages(pages)
        if not chunks:
            return {
                "summary": "ไม่พบข้อความที่อ่านได้ในไฟล์ PDF แม้จะลองทำ OCR แล้ว",
                "ocr_needed_pages": ocr_needed_pages,
                "ocr_completed_pages": ocr_completed_pages,
                "remaining_ocr_pages": remaining_ocr_pages,
                "total_pages": len(pages),
                "chunks_count": 0,
            }

        # Step 4: Map - summarize each chunk
        partial_summaries = []
        for idx, chunk in enumerate(chunks, start=1):
            if idx > 1:
                time.sleep(4)
            map_prompt = f"""
คุณเป็นผู้ช่วยวิเคราะห์เอกสารสองภาษา (ไทย/อังกฤษ)
จงสรุปเนื้อหาส่วนที่ {idx}/{len(chunks)} (หน้า {chunk['pages']}) โดยรักษาข้อเท็จจริง ตัวเลข และคำศัพท์เฉพาะสำคัญ
เขียนสรุปเป็น {output_lang}

เนื้อหา:
{chunk['content']}
"""
            partial_summaries.append(f"### ส่วนที่ {idx} (หน้า {chunk['pages']})\n" + self._call_llm(map_prompt))

        # Step 5: Reduce - combine into final summary
        reduce_prompt = f"""
จงเรียบเรียงบทสรุปย่อยต่อไปนี้ให้เป็นรายงานสรุปฉบับสมบูรณ์เพียงฉบับเดียว
- ภาษาที่ใช้: {output_lang}
- รูปแบบการนำเสนอ: {style}
- อ้างอิงเลขหน้าเมื่อสำคัญ และไม่แต่งข้อมูลเพิ่มนอกเหนือจากต้นฉบับ

บทสรุปย่อย:
{"\n\n".join(partial_summaries)}
"""
        final_summary = self._call_llm(reduce_prompt)

        return {
            "summary": final_summary,
            "ocr_needed_pages": ocr_needed_pages,
            "ocr_completed_pages": ocr_completed_pages,
            "remaining_ocr_pages": remaining_ocr_pages,
            "total_pages": len(pages),
            "chunks_count": len(chunks),
        }