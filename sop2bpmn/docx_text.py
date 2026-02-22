from typing import List
from zipfile import ZipFile
import xml.etree.ElementTree as ET


def extract_paragraphs(docx_path: str) -> List[str]:
    with ZipFile(docx_path) as z:
        with z.open("word/document.xml") as f:
            tree = ET.parse(f)
    ns = {
        "w": "http://schemas.openxmlformats.org/wordprocessingml/2006/main",
    }
    paragraphs: List[str] = []
    for p in tree.findall(".//w:p", ns):
        texts: List[str] = []
        for t in p.findall('.//w:t', ns):
            texts.append(t.text or "")
        line = "".join(texts).strip()
        if line:
            paragraphs.append(line)
    return paragraphs
