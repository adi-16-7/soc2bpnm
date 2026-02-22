from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional
from sop2bpmn.docx_text import extract_paragraphs
from sop2bpmn.parser import parse_sop
from sop2bpmn.generator import from_steps, to_bpmn_xml


class ConvertResponse(BaseModel):
    bpmn: str
    steps: List[dict]


app = FastAPI(title="SOP → BPMN Converter")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.post("/convert", response_model=ConvertResponse)
async def convert(file: Optional[UploadFile] = File(None), text: Optional[str] = Form(None), title: Optional[str] = Form(None)):
    if file is None and not text:
        raise HTTPException(status_code=400, detail="Provide a .docx, .txt, .pdf, or text content")
    if file is not None:
        data = await file.read()
        filename = (file.filename or "").lower()
        content_type = (file.content_type or "").lower()
        if filename.endswith(".docx") or "officedocument.wordprocessingml.document" in content_type:
            paras = extract_paragraphs_from_bytes(data)
        elif filename.endswith(".txt") or content_type.startswith("text/"):
            paras = extract_text_lines_from_bytes(data)
        elif filename.endswith(".pdf") or content_type == "application/pdf":
            paras = extract_pdf_lines_from_bytes(data)
        else:
            raise HTTPException(status_code=400, detail="Unsupported file type. Use .docx, .txt, or .pdf")
    else:
        lines = [l.strip() for l in (text or "").splitlines() if l.strip()]
        paras = lines
    steps_objs = parse_sop(paras)
    steps_dicts = [s.__dict__ for s in steps_objs]
    model = from_steps(steps_dicts, title=title)
    xml = to_bpmn_xml(model)
    return ConvertResponse(bpmn=xml, steps=steps_dicts)


def extract_paragraphs_from_bytes(data: bytes) -> List[str]:
    import io
    from zipfile import ZipFile
    import xml.etree.ElementTree as ET
    with ZipFile(io.BytesIO(data)) as z:
        with z.open("word/document.xml") as f:
            tree = ET.parse(f)
    ns = {"w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main"}
    res: List[str] = []
    for p in tree.findall(".//w:p", ns):
        texts: List[str] = []
        for t in p.findall('.//w:t', ns):
            texts.append(t.text or "")
        line = "".join(texts).strip()
        if line:
            res.append(line)
    return res


def extract_text_lines_from_bytes(data: bytes) -> List[str]:
    try:
        txt = data.decode("utf-8")
    except UnicodeDecodeError:
        txt = data.decode("latin-1", errors="ignore")
    return [l.strip() for l in txt.splitlines() if l.strip()]


def extract_pdf_lines_from_bytes(data: bytes) -> List[str]:
    from PyPDF2 import PdfReader
    import io
    lines: List[str] = []
    reader = PdfReader(io.BytesIO(data))
    for page in reader.pages:
        content = page.extract_text() or ""
        for l in content.splitlines():
            l = l.strip()
            if l:
                lines.append(l)
    return lines
