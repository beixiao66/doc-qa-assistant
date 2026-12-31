from pathlib import Path


def split_into_chunks(document_text):
    chunks = []
    current_title = None
    current_lines = []

    for line in document_text.splitlines():
        if line.startswith("## "):
            if current_title is not None:
                chunks.append({
                    "title": current_title,
                    "text": "\n".join(current_lines).strip(),
                })

            current_title = line.removeprefix("## ").strip()
            current_lines = [line]
        elif current_title is not None:
            current_lines.append(line)

    if current_title is not None:
        chunks.append({
            "title": current_title,
            "text": "\n".join(current_lines).strip(),
        })

    return chunks

def main():
    document_path = Path(__file__).parent / "knowledge" / "campus_faq.md"
    document_text = document_path.read_text(encoding="utf-8")

    chunks = split_into_chunks(document_text)

    for chunk in chunks:
        print(f"标题：{chunk['title']}，字符数：{len(chunk['text'])}")

if __name__ == "__main__":
    main()