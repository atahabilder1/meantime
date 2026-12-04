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


_JOIN_WORDS = ("by", "of", "for", "to", "and", "with", "on", "in", "via", "through", "from",
               "a", "an", "the", "using")


def _meta_title(pdf: Path) -> str | None:
    """The PDF's embedded Title, if it looks like a real paper title."""
    try:
        info = subprocess.run(["pdfinfo", str(pdf)], capture_output=True, text=True).stdout
    except FileNotFoundError:
        return None
    m = re.search(r"^Title:\s*(.+)$", info, re.M)
    t = m[1].strip() if m else ""
    if len(t) < 12 or " " not in t or "_" in t or re.search(r"\.(docx?|tex|pdf)$", t, re.I):
        return None
    return t


def _is_author_line(line: str) -> bool:
    if re.search(r"[,@∗†‡]|Universit|Institute|arXiv", line):
        return True
    words = line.split()  # "Yuqiang Sun": 2-4 capitalized words, nothing else
    return 2 <= len(words) <= 4 and all(re.fullmatch(r"[A-Z][\w.'-]*", w) for w in words)


def _fix_small_caps(title: str) -> str:
    """pdftotext renders small caps as 'S MART I NV' / 'T OP L OC'; glue the name back."""
    head, sep, rest = title.partition(":")
    if sep and re.fullmatch(r"(?:[A-Z] ?[A-Z]+ ?)+", head.strip()) and " " in head.strip():
        return head.replace(" ", "") + sep + rest
    return title


def title_of(text: str, pdf: Path | None = None) -> str:
    """Paper title: PDF metadata if usable, else the first text block (wrapped lines joined)."""
    if pdf is not None and (t := _meta_title(pdf)):
        return t
    lines = [ln.strip() for ln in text.splitlines()]
    for i, line in enumerate(lines):
        if len(line) > 15 and not re.match(
                r"(abstract|arxiv|published as|journal of|proceedings|this paper is)", line, re.I):
            parts = [line]
            for nxt in lines[i + 1:i + 4]:
                prev = parts[-1]
                last = prev.split()[-1]
                wraps = prev.endswith((":", "-")) or last.lower() in _JOIN_WORDS or "-" in last
                if not nxt or (_is_author_line(nxt) and not wraps) or re.search(r"[,@∗†]", nxt):
                    break
                parts.append(nxt)
            return _fix_small_caps(" ".join(parts))[:200]
    return "Untitled paper"
