
from app.services.rag_service import retrieve_documents


question = "How should we retain At-Risk customers?"

results = retrieve_documents(
    question=question,
    top_k=4
)

print("\nRetrieved documents:")

for index, result in enumerate(results, start=1):
    print(f"\n--- Result {index} ---")
    print("Source:", result["source"])
    print("Title:", result["title"])
    print("Distance:", result["distance"])
    print("Content:", result["text"])
