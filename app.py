from pathlib import Path
from PIL import Image
import streamlit as st
from dotenv import load_dotenv
from agent import BilingualPDFSummarizerAgent
from tools.pdf_exporter import build_summary_pdf

load_dotenv()

ASSETS_DIR = Path(__file__).parent / "assets"
KITTY_ICON_PATH = ASSETS_DIR / "kitty_puffer.png"

FONT_MAP = {
    "Noto Sans Thai": {
        "ttf": ASSETS_DIR / "fonts" / "NotoSansThai-Regular.ttf",
        "css": "Noto Sans Thai",
        "google_url": "https://fonts.googleapis.com/css2?family=Noto+Sans+Thai:wght@400;600;700&display=swap",
    },
    "Sarabun": {
        "ttf": ASSETS_DIR / "fonts" / "Sarabun-Regular.ttf",
        "css": "Sarabun",
        "google_url": "https://fonts.googleapis.com/css2?family=Sarabun:wght@400;600;700&display=swap",
    },
}

kitty_img = Image.open(KITTY_ICON_PATH) if KITTY_ICON_PATH.exists() else None

st.set_page_config(
    page_title="Bilingual PDF Summarizer Agent",
    page_icon=kitty_img if kitty_img else "🎀",
    layout="wide",
)


def apply_pastel_latte_theme(font_cfg: dict) -> None:
    # โหลด Google Font ตามที่ผู้ใช้เลือก
    st.markdown(
        f'<link href="{font_cfg["google_url"]}" rel="stylesheet">',
        unsafe_allow_html=True,
    )

    # ใส่ฟอนต์ให้ทั้งหน้าเว็บ
    st.markdown(
        f"""
        <style>
        html, body, [class*="css"], .stMarkdown, p, li, h1, h2, h3, label, button {{
            font-family: '{font_cfg["css"]}', sans-serif !important;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

    # ธีมพื้นหลังสีครีม + ปุ่มกดโทนเดิม
    st.markdown(
        """
        <style>
        /* พื้นหลังหลักโทนสีครีม */
        .stApp {
            background: #F2DDD0;
            color: #5C4742;
        }

        /* Sidebar โทน Cream ตัดขอบสี Latte */
        [data-testid="stSidebar"] {
            background-color: #F2DDD0;
            border-right: 1.5px solid #D9C4B8;
        }

        /* หัวข้อหลัก */
        h1, h2, h3 {
            color: #6E4F49 !important;
        }

        /* ปุ่ม Primary และปุ่มดาวน์โหลด โทน Flamingo + Pink lemonade (คงสีเดิม) */
        .stButton > button[kind="primary"],
        .stDownloadButton > button {
            background-color: #F2A0A0;
            color: #4A2E2B;
            border: 1px solid #D9C4B8;
            border-radius: 12px;
            font-weight: 700;
            box-shadow: 0 2px 6px rgba(217, 196, 184, 0.45);
            transition: all 0.2s ease;
        }
        .stButton > button[kind="primary"]:hover,
        .stDownloadButton > button:hover {
            background-color: #E11D2A;
            color: #FFFFFF;
            border-color: #E11D2A;
        }

        /* กล่องอัปโหลดไฟล์โทน Light grey ขอบ Latte */
        [data-testid="stFileUploaderDropzone"] {
            background-color: #F0F2F2;
            border: 1.5px dashed #D9C4B8;
            border-radius: 14px;
        }

        /* การ์ด Metric โทน Light grey ขอบ Latte */
        [data-testid="stMetric"] {
            background-color: #F0F2F2;
            border: 1.5px solid #D9C4B8;
            border-radius: 14px;
            padding: 12px 16px;
        }

        /* กล่องผลลัพธ์สรุป */
        .summary-card {
            background-color: rgba(240, 242, 242, 0.92);
            border: 1.5px solid #D9C4B8;
            border-radius: 16px;
            padding: 20px 24px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


if "result" not in st.session_state:
    st.session_state.result = None

with st.sidebar:
    s_col1, s_col2 = st.columns([0.28, 0.72], vertical_alignment="center")
    with s_col1:
        if kitty_img:
            st.image(kitty_img, width=44)
    with s_col2:
        st.header("ตั้งค่าการสรุป")

    enable_ocr = st.toggle("เปิดใช้ OCR สำหรับหน้าสแกน/รูปภาพ", value=True)
    output_lang = st.selectbox(
        "ภาษาของบทสรุป",
        ["ภาษาไทย", "English", "สองภาษา (ไทย + English)"],
    )
    style = st.selectbox(
        "รูปแบบการสรุป",
        [
            "สรุปประเด็นสำคัญ (Bullet Points)",
            "Executive Summary (ภาพรวมผู้บริหาร)",
            "สรุปเชิงลึก + ข้อควรระวัง/ตัวเลขสำคัญ",
        ],
    )
    selected_font = st.selectbox(
        "ฟอนต์ (หน้าเว็บ & PDF)",
        list(FONT_MAP.keys()),
        key="font_selector",
    )
    model_name = st.selectbox("โมเดล", ["gemini-3.5-flash-lite"])

apply_pastel_latte_theme(FONT_MAP[selected_font])

# ส่วนหัวพร้อมไอคอนคิตตี้
header_col1, header_col2 = st.columns([0.1, 0.9], vertical_alignment="center")
with header_col1:
    if kitty_img:
        st.image(kitty_img, width=68)
with header_col2:
    st.title("Bilingual PDF Summarizer Agent (ไทย / English)")
    st.caption("อัปโหลดไฟล์ PDF ภาษาไทยหรืออังกฤษ เพื่อให้ AI Agent แยกเนื้อหาและสรุปประเด็นสำคัญ")

uploaded_file = st.file_uploader("เลือกไฟล์ PDF", type=["pdf"])

if uploaded_file is not None:
    if st.button("เริ่มสรุปเอกสาร", type="primary"):
        with st.spinner("Agent กำลังอ่านและสรุปเอกสาร..."):
            agent = BilingualPDFSummarizerAgent(model=model_name)
            st.session_state.result = agent.run(
                pdf_bytes=uploaded_file.getvalue(),
                output_lang=output_lang,
                style=style,
                enable_ocr=enable_ocr,
            )

if st.session_state.result:
    res = st.session_state.result
    col1, col2, col3 = st.columns(3)
    col1.metric("จำนวนหน้าทั้งหมด", res["total_pages"])
    col2.metric("จำนวน Chunk ที่ประมวลผล", res.get("chunks_count", 0))
    col3.metric("หน้าที่ทำ OCR สำเร็จ", len(res.get("ocr_completed_pages", [])))

    if res.get("remaining_ocr_pages"):
        st.warning(f"ยังมีหน้าที่ข้อความน้อยหรืออ่านไม่ออก: หน้า {res['remaining_ocr_pages']}")

    st.divider()
    st.markdown('<div class="summary-card">', unsafe_allow_html=True)
    st.markdown(res["summary"])
    st.markdown("</div>", unsafe_allow_html=True)

    dl_col1, dl_col2 = st.columns(2)
    with dl_col1:
        st.download_button(
            label="ดาวน์โหลดบทสรุป (.md)",
            data=res["summary"],
            file_name="summary.md",
            mime="text/markdown",
            key="download_summary_md",
        )
    with dl_col2:
        try:
            pdf_bytes = build_summary_pdf(res["summary"], font_name=selected_font)
            st.download_button(
                label="ดาวน์โหลดบทสรุป (.pdf)",
                data=pdf_bytes,
                file_name="summary.pdf",
                mime="application/pdf",
                key="download_summary_pdf",
            )
        except FileNotFoundError as e:
            st.caption(f"ยังไม่ได้เพิ่มฟอนต์ PDF: {e}")