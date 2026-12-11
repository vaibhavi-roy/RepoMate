from dataclasses import dataclass

@dataclass
class Chunk:
    text: str
    source: str
    start_line: int
    end_line: int

def chunk_text(text: str, source: str, chunk_lines: int = 50, overlap_lines: int = 8):
    if chunk_lines <= 0 or overlap_lines < 0 or overlap_lines >= chunk_lines:
        raise ValueError("Require chunk_lines > overlap_lines >= 0.")
    lines = text.splitlines()
    output = []
    step = chunk_lines - overlap_lines
    for start in range(0, len(lines), step):
        end = min(start + chunk_lines, len(lines))
        body = "\n".join(lines[start:end]).strip()
        if body:
            output.append(Chunk(body, source, start + 1, end))
        if end == len(lines):
            break
    return output
