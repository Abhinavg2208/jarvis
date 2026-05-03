"""File and video analysis helpers: extract text from resumes, YouTube transcripts, etc."""
import os
import re
from pathlib import Path


def _expand(p: str) -> Path:
    return Path(os.path.expanduser(p)).resolve()


def extract_file_text(path: str) -> str:
    """Extract plain text from PDF, DOCX, or TXT. Returns up to ~15k chars."""
    p = _expand(path)
    if not p.exists():
        return f"File not found: {p}"
    suffix = p.suffix.lower()
    try:
        if suffix == ".pdf":
            from pypdf import PdfReader
            reader = PdfReader(str(p))
            text = "\n".join((page.extract_text() or "") for page in reader.pages)
        elif suffix in (".docx",):
            import docx
            d = docx.Document(str(p))
            text = "\n".join(para.text for para in d.paragraphs)
        elif suffix in (".txt", ".md", ".rtf"):
            text = p.read_text(encoding="utf-8", errors="replace")
        else:
            return f"Unsupported file type: {suffix}. Supported: pdf, docx, txt, md."
    except Exception as e:
        return f"Error reading {p.name}: {e}"
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text[:15000] or "(file was empty)"


def youtube_transcript(url_or_id: str) -> str:
    """Fetch transcript for a YouTube video. Returns plain text."""
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
    except ImportError:
        return "youtube-transcript-api not installed"
    # Extract video ID from common URL formats
    m = re.search(r"(?:v=|youtu\.be/|/embed/|/shorts/)([A-Za-z0-9_-]{11})", url_or_id)
    video_id = m.group(1) if m else url_or_id.strip()
    try:
        chunks = YouTubeTranscriptApi.get_transcript(video_id)
        text = " ".join(c["text"] for c in chunks)
        return text[:15000]
    except Exception as e:
        return f"Error fetching transcript: {e}"
