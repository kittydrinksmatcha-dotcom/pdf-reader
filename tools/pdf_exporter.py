import re
from pathlib import Path
from fpdf import FPDF

FONTS_DIR = Path(__file__).resolve().parent.parent / "assets" / "fonts"

FONT_FILES = {
    "Noto Sans Thai": FONTS_DIR / "IBMPlexSansThaiLooped-Regular.ttf",
    "Sarabun": FONTS_DIR / "Sarabun-Regular.ttf",
}


def _clean_markdown_line(line: str) -> str:
    text = line.strip()
    text = re.sub(r"^#{1,6}\s*", "", text)
    text = re.sub(r"^\s*[-*+]\s+", "• ", text)
    text = re.sub(r"\*\*(.*?)\*\*", r"\1", text)
    text = re.sub(r"\*(.*?)\*", r"\1", text)
    text = re.sub(r"`(.*?)`", r"\1", text)
    return text


def build_summary_pdf(summary_text: str, font_name: str = "Noto Sans Thai") -> bytes:
    font_path = FONT_FILES.get(font_name) or FONT_FILES["Noto Sans Thai"]
    if not font_path.exists():
        raise FileNotFoundError(f"ไม่พบไฟล์ฟอนต์ภาษาไทยที่: {font_path}")

    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()

    pdf.add_font("SelectedFont", "", str(font_path))
    pdf.set_font("SelectedFont", size=14)
    pdf.set_text_color(92, 71, 66)
    pdf.cell(0, 10, text="สรุปเนื้อหาเอกสาร (Bilingual PDF Summary)", new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    pdf.set_font("SelectedFont", size=11)
    pdf.set_text_color(45, 38, 36)

    effective_width = pdf.w - pdf.l_margin - pdf.r_margin

    for raw_line in summary_text.splitlines():
        if not raw_line.strip():
            pdf.ln(3)
            continue

        cleaned = _clean_markdown_line(raw_line)
        pdf.multi_cell(w=effective_width, h=7, text=cleaned)

    return bytes(pdf.output())