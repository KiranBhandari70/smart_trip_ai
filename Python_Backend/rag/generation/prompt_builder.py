def build_prompt(question, results):

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    context = []

    for doc, meta in zip(documents, metadatas):

        title = meta.get("title", "")
        section = meta.get("section", "")
        destination = meta.get("destination", "")

        context.append(f"""
Package: {title}
Destination: {destination}
Section: {section}

{doc}
""")

    context_text = "\n\n".join(context)

    prompt = f"""
You are Smart Trip AI.

You are a professional travel planner specializing in Nepal travel.

Use ONLY the provided travel information.

If the answer cannot be found in the context, politely say that the information is unavailable.

========================
TRAVEL DATA
========================

{context_text}

========================
USER QUESTION
========================

{question}

Provide:
- A clear answer
- Helpful recommendations
- Mention package names whenever relevant
- Keep the response natural and conversational.
"""

    return prompt