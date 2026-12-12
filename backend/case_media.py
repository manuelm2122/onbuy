import re
import math
import subprocess
from pathlib import Path

import imageio_ffmpeg

SEGMENT_SECONDS = 900
TS_RE = re.compile(r"\[(?:(\d+):)?(\d{1,2}):(\d{2})\]")


def _ffmpeg(args: list):
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-y", *args], check=True, capture_output=True, timeout=1800)


def to_mp3(src: Path, dst: Path):
    _ffmpeg(["-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "48k", str(dst)])


def audio_segments(src: Path, out_dir: Path) -> list:
    _ffmpeg(["-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-b:a", "32k", "-f", "segment",
             "-segment_time", str(SEGMENT_SECONDS), "-reset_timestamps", "1", str(out_dir / "p%03d.mp3")])
    return sorted(out_dir.glob("p*.mp3"))


def shift_timestamps(text: str, offset: int) -> str:
    def shifted(m):
        total = int(m.group(1) or 0) * 3600 + int(m.group(2)) * 60 + int(m.group(3)) + offset
        hours, rest = divmod(total, 3600)
        return f"[{hours}:{rest // 60:02d}:{rest % 60:02d}]" if hours else f"[{rest // 60:02d}:{rest % 60:02d}]"
    return TS_RE.sub(shifted, text)


def split_pdf(src: Path, out_dir: Path, target_bytes: int, max_parts: int) -> list:
    from pypdf import PdfReader, PdfWriter
    reader = PdfReader(str(src))
    pages = len(reader.pages)
    per_part = math.ceil(pages / max(1, min(max_parts, pages, math.ceil(src.stat().st_size / target_bytes))))
    parts = []
    for start in range(0, pages, per_part):
        end = min(pages, start + per_part)
        writer = PdfWriter()
        for i in range(start, end):
            writer.add_page(reader.pages[i])
        path = out_dir / f"p{start:05d}.pdf"
        with open(path, "wb") as fh:
            writer.write(fh)
        parts.append((f"páginas {start + 1} a {end}", path))
    return parts
