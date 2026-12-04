"""Step 1 — get clean text out of a paper (PDF path or arXiv id/URL)."""
import re
import subprocess
import tempfile
import urllib.request
from pathlib import Path


def _arxiv_pdf_url(ref: str) -> str | None:
    m = re.search(r"arxiv\.org/(?:abs|pdf)/([\w.]+?)(?:v\d+)?(?:\.pdf)?$", ref) or \
        re.fullmatch(r"(\d{4}\.\d{4,5})(?:v\d+)?", ref)
    return f"https://arxiv.org/pdf/{m.group(1)}" if m else None


def fetch(ref: str) -> Path:
    """Return a local PDF path for a file path, an arXiv id, or a URL."""
    p = Path(ref).expanduser()
    if p.is_file():
        return p
    url = _arxiv_pdf_url(ref) or (ref if ref.startswith("http") else None)
    if not url:
        raise SystemExit(f"Not a PDF path, arXiv id, or URL: {ref}")
    dest = Path(tempfile.gettempdir()) / (re.sub(r"\W+", "_", ref)[-40:] + ".pdf")
    urllib.request.urlretrieve(url, dest)
    return dest


def to_text(pdf: Path, max_chars: int = 60_000) -> str:
    """Extract text with pdftotext and lightly clean it for an LLM."""
    raw = subprocess.run(["pdftotext", "-q", str(pdf), "-"],
                         capture_output=True, text=True).stdout
    # drop page numbers / form-feeds, collapse blank runs, cut references tail
    raw = raw.replace("\f", "\n")
    raw = re.sub(r"\n\s*\d+\s*\n", "\n", raw)
    cut = re.search(r"\n\s*(references|bibliography)\s*\n", raw, re.I)
    if cut:
        raw = raw[: cut.start()]
    raw = re.sub(r"\n{3,}", "\n\n", raw).strip()
    return raw[:max_chars]


def title_of(text: str) -> str:
    for line in text.splitlines():
        line = line.strip()
        if len(line) > 15 and not line.lower().startswith(("abstract", "arxiv")):
            return line[:120]
    return "Untitled paper"
