from rag.retrieval.retriever import Retriever


def main():

    retriever = Retriever()

    query = input("Question: ")

    results = retriever.search(query)

    print("\nTop Results\n")

    documents = results["documents"][0]
    metadatas = results["metadatas"][0]

    for i, (doc, meta) in enumerate(zip(documents, metadatas), start=1):

        print("=" * 70)
        print(f"Result {i}")
        print("=" * 70)

        print("Title :", meta.get("title"))
        print("Section :", meta.get("section"))
        print("Destination :", meta.get("destination"))
        print()

        print(doc)
        print()

if __name__ == "__main__":

    main()