"""Build knowledge/passages.jsonl: manual passages + ~150-word chunks of the PDFs in knowledge/sources/.
Add the dataset paper, CISA/NIST DDoS guidance PDFs etc. to sources.json and rerun.
  python build_kb.py"""
import json, re
from pathlib import Path
from pypdf import PdfReader

K = Path(__file__).parent / "knowledge"
out = [json.loads(l) for l in open(K / "manual_passages.jsonl", encoding="utf-8") if l.strip()]
for src in json.loads((K / "sources.json").read_text()):
    pdf = PdfReader(K / "sources" / src["file"])
    for pno, page in enumerate(pdf.pages, start=1):
        words = re.sub(r"\s+", " ", page.extract_text() or "").split(" ")
        for j in range(0, len(words), 150):
            chunk = " ".join(words[j:j + 150]).strip()
            if len(chunk) > 200:
                out.append({"passage_id": f"{src['prefix']}-p{pno}-{j // 150 + 1}", "title": src["title"],
                            "source": f"{src['title']}, page {pno}", "url": src["url"], "verbatim": True, "text": chunk})
with open(K / "passages.jsonl", "w", encoding="utf-8") as f:
    for p in out:
        f.write(json.dumps(p, ensure_ascii=False) + "\n")
print(f"{len(out)} passages written to {K / 'passages.jsonl'}")
