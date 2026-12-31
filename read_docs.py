from pathlib import Path

document_path = Path(__file__).parent / "knowledge" / "campus_faq.md"
document_text = document_path.read_text(encoding="utf-8")

print(document_text)