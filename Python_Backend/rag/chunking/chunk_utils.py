import re

def clean_text(text: str) -> str:
    """
    Clean text before chunking.
    """

    if not text:
        return ""

    text = text.replace("\xa0", " ")
    text = text.replace("\t", " ")
    text = re.sub(r"\s+", " ", text)

    return text.strip()


def split_into_sentences(text: str):
    """
    Split paragraph into sentences.
    """

    text = clean_text(text)

    if not text:
        return []

    sentences = re.split(r'(?<=[.!?])\s+', text)

    return [s.strip() for s in sentences if s.strip()]


def make_chunk(
    package_id,
    title,
    section,
    content,
    metadata=None
):
    """
    Standard chunk format.
    """

    return {
        "package_id": package_id,
        "title": title,
        "section": section,
        "content": clean_text(content),
        "metadata": metadata or {}
    }