
import os
import json
import hashlib
import math

from dotenv import load_dotenv
from google import genai
from google.genai import types

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

EMBEDDING_MODEL = "gemini-embedding-001"

POLICY_FOLDER = "policy_docs"
CACHE_FILE = "embeddings_cache.json"

CHUNK_SIZE = 250
CHUNK_OVERLAP = 40


# Split policy text into smaller chunks
def chunk_text(text, chunk_size=CHUNK_SIZE, overlap=CHUNK_OVERLAP):

    words = text.split()
    chunks = []

    start = 0

    while start < len(words):

        end = start + chunk_size

        chunk = " ".join(words[start:end])

        if chunk.strip():
            chunks.append(chunk)

        start += chunk_size - overlap

    return chunks


# Generate a unique hash for each chunk
def get_chunk_hash(text):

    return hashlib.sha256(
        text.encode("utf-8")
    ).hexdigest()


# Load existing embedding cache
def load_cache():

    if os.path.exists(CACHE_FILE):

        with open(CACHE_FILE, "r", encoding="utf-8") as file:
            return json.load(file)

    return {}


# Save embedding cache
def save_cache(cache):

    with open(CACHE_FILE, "w", encoding="utf-8") as file:

        json.dump(cache, file)


# Read and split all policy documents
def load_policy_chunks():

    all_chunks = []

    for filename in os.listdir(POLICY_FOLDER):

        if not filename.endswith(".txt"):
            continue

        filepath = os.path.join(POLICY_FOLDER, filename)

        with open(filepath, "r", encoding="utf-8") as file:
            text = file.read()

        chunks = chunk_text(text)

        for chunk in chunks:

            all_chunks.append({
                "source": filename,
                "text": chunk
            })

    return all_chunks


# Create embeddings only for chunks missing from cache
def build_policy_index():

    chunks = load_policy_chunks()
    cache = load_cache()

    missing_chunks = []

    for chunk in chunks:

        chunk_hash = get_chunk_hash(chunk["text"])

        if chunk_hash not in cache:
            missing_chunks.append((chunk_hash, chunk["text"]))

    if missing_chunks:

        print("Generating embeddings for new policy chunks...")

        texts = [
            item[1] for item in missing_chunks
        ]

        response = client.models.embed_content(
            model=EMBEDDING_MODEL,
            contents=texts,
            config=types.EmbedContentConfig(
                task_type="RETRIEVAL_DOCUMENT"
            )
        )

        for item, embedding in zip(
            missing_chunks,
            response.embeddings
        ):

            chunk_hash = item[0]

            cache[chunk_hash] = embedding.values

        save_cache(cache)

        print("New embeddings saved to cache.")

    else:

        print("All policy embeddings already cached!")

    # Attach cached vectors to their original chunks
    for chunk in chunks:

        chunk_hash = get_chunk_hash(chunk["text"])

        chunk["embedding"] = cache[chunk_hash]

    return chunks


# Calculate cosine similarity
def cosine_similarity(vector_a, vector_b):

    dot_product = sum(
        a * b for a, b in zip(vector_a, vector_b)
    )

    magnitude_a = math.sqrt(
        sum(a * a for a in vector_a)
    )

    magnitude_b = math.sqrt(
        sum(b * b for b in vector_b)
    )

    if magnitude_a == 0 or magnitude_b == 0:
        return 0

    return dot_product / (magnitude_a * magnitude_b)


# Search policy documents
def search_policy_docs(query: str, top_k=3):

    chunks = build_policy_index()

    query_response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=query,
        config=types.EmbedContentConfig(
            task_type="RETRIEVAL_QUERY"
        )
    )

    query_embedding = query_response.embeddings[0].values

    results = []

    for chunk in chunks:

        score = cosine_similarity(
            query_embedding,
            chunk["embedding"]
        )

        results.append({
            "source": chunk["source"],
            "text": chunk["text"],
            "score": score
        })

    results.sort(
        key=lambda item: item["score"],
        reverse=True
    )

    return results[:top_k]


# Test the retrieval system
if __name__ == "__main__":

    print("\nTICKETPILOT POLICY SEARCH TEST\n")

    index = build_policy_index()

    print("Total policy chunks:", len(index))

    query = "How many days do customers have to request a refund?"

    results = search_policy_docs(query)

    print("\nSearch Query:", query)

    for result in results:

        print("\nSource:", result["source"])
        print("Similarity:", round(result["score"], 4))
        print("Policy:", result["text"])

    print("\nPolicy search test completed!")
