from app.ingestion.extractors.text import Block

SIZE, OVERLAP = 1000, 150  # characters; tune during evaluation


def chunk(blocks: list[Block]) -> list[Block]:
    chunks = []
    for block in blocks:
        text, start = block.text, 0
        while start < len(text):
            end = min(start + SIZE, len(text))
            if end < len(text):
                for separator in ("\n\n", "\n", ". ", " "):
                    cut = text.rfind(separator, start + SIZE // 2, end)
                    if cut != -1:
                        end = cut + len(separator)
                        break
            chunks.append(block._replace(text=text[start:end].strip()))
            if end == len(text):
                break
            start = end - OVERLAP
    return [c for c in chunks if c.text]