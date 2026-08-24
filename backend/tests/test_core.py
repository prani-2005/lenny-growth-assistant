from app.rag import chunk_text,fallback_embedding,cosine
from app.sanitize import sanitize_html
def test_chunking(): assert len(chunk_text("word "*1600))>=2
def test_embedding_similarity(): assert cosine(fallback_embedding("product market fit retention"),fallback_embedding("retention proves product market fit"))>cosine(fallback_embedding("product market fit"),fallback_embedding("weather forecast rain"))
def test_sanitizer():
    clean=sanitize_html('<p onclick="alert(1)">Safe</p><script>alert(2)</script>')
    assert "script" not in clean and "onclick" not in clean and "Safe" in clean
