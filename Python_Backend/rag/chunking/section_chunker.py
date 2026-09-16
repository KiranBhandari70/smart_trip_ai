import re

def clean_text(text):
    if not text:
        return ""

    text = re.sub(r"\s+", " ", text)
    return text.strip()


def make_chunk(
    package,
    section,
    text,
    metadata=None
):
    if not text:
        return None

    text = clean_text(text)

    if len(text) < 20:
        return None

    return {
        "package_id": package["_id"],
        "title": package.get("title"),
        "operator": package.get("operator"),
        "destination": package.get("destination"),
        "duration": package.get("duration"),
        "difficulty": package.get("difficulty"),
        "price": package.get("price"),
        "url": package.get("url"),

        "section": section,

        "text": text,

        "metadata": metadata or {}
    }


def chunk_package(package):

    chunks = []

    overview = make_chunk(
        package,
        "overview",
        package.get("overview")
    )

    if overview:
        chunks.append(overview)

    highlights = package.get("highlights", [])

    if highlights:

        highlight_text = "\n".join(highlights)

        chunk = make_chunk(
            package,
            "highlights",
            highlight_text
        )

        if chunk:
            chunks.append(chunk)

    itinerary = package.get("itinerary", [])

    for day in itinerary:

        chunk = make_chunk(

            package,

            "itinerary",

            day.get("description"),

            {
                "day": day.get("day")
            }

        )

        if chunk:
            chunks.append(chunk)

    includes = package.get("cost_includes", [])

    if includes:

        chunk = make_chunk(

            package,

            "cost_includes",

            "\n".join(includes)

        )

        if chunk:
            chunks.append(chunk)

    excludes = package.get("cost_excludes", [])

    if excludes:

        chunk = make_chunk(

            package,

            "cost_excludes",

            "\n".join(excludes)

        )

        if chunk:
            chunks.append(chunk)

    faqs = package.get("faqs", [])

    for faq in faqs:

        text = f"Q: {faq.get('question')}\nA: {faq.get('answer')}"

        chunk = make_chunk(

            package,

            "faq",

            text

        )

        if chunk:
            chunks.append(chunk)

    return chunks