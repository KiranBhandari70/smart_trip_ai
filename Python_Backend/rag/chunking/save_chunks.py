from config.db import db
from models.travel_package import travel_packages
from rag.chunking.section_chunker import chunk_package

chunk_collection = db["travel_chunks"]


def build_chunks():

    print("=" * 60)
    print("CREATING CHUNKS")
    print("=" * 60)

    chunk_collection.delete_many({})

    total_packages = travel_packages.count_documents({})

    total_chunks = 0

    for i, package in enumerate(travel_packages.find(), start=1):

        chunks = chunk_package(package)

        if chunks:
            chunk_collection.insert_many(chunks)
            total_chunks += len(chunks)

        print(
            f"[{i}/{total_packages}] "
            f"{package.get('title')} -> {len(chunks)} chunks"
        )

    print()
    print("=" * 60)
    print("FINISHED")
    print("=" * 60)
    print(f"Packages : {total_packages}")
    print(f"Chunks   : {total_chunks}")