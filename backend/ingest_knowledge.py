
from app.services.rag_service import ingest_knowledge_base


if __name__ == "__main__":

    try:
        result = ingest_knowledge_base()

        print("\nKnowledge base ingestion completed!")

        for key, value in result.items():
            print(f"{key}: {value}")

    except Exception as error:
        print(f"Ingestion failed: {error}")
        raise
