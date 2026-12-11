import pytest
from rag.chunker import chunk_text

def test_chunk_text_has_overlap():
    lines = "\n".join(f"line {i}" for i in range(1, 101))
    chunks = chunk_text(lines, "main.py", chunk_lines=20, overlap_lines=5)
    assert len(chunks) > 1
    assert chunks[0].start_line == 1
    assert chunks[0].end_line == 20
    assert chunks[1].start_line == 16

def test_invalid_overlap():
    with pytest.raises(ValueError):
        chunk_text("hello", "a.py", chunk_lines=5, overlap_lines=5)
