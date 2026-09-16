from config.db import db

from rag.embeddings.embedder import Embedder
from rag.embeddings.vector_store import VectorStore


chunk_collection = db["travel_chunks"]


def main():

    embedder = Embedder()
    vector_store = VectorStore()

    chunks = list(chunk_collection.find())

    print(f"found {len(chunks)} chunks")

    ids = []
    documents = []
    embeddings = []
    metadatas = []

    for index, chunk in enumerate(chunks, start=1):

        text = chunk["text"]

        embedding = embedder.embed(text)

        ids.append(str(chunk["_id"]))

        documents.append(text)

        embeddings.append(embedding)

        metadata = {}

        if chunk.get("title"):
            metadata["title"] = str(chunk["title"])

        if chunk.get("package_id"):
            metadata["package_id"] = str(chunk["package_id"])

        if chunk.get("section"):
            metadata["section"] = str(chunk["section"])

        if chunk.get("url"):
            metadata["url"] = str(chunk["url"])

        if chunk.get("destination"):
            metadata["destination"] = str(chunk["destination"])

        metadatas.append(metadata)

        if index % 100 == 0:

            print(f"{index}/{len(chunks)} embedded")
        
    print(type(metadatas[0]))
    print(metadatas[0])

    vector_store.add(

        ids=ids,

        documents=documents,

        embeddings=embeddings,

        metadatas=metadatas

    )

    print("done")


if __name__ == "__main__":

    main()