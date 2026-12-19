
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models import Dataset, ChatLog
from app.schemas.chat import ChatRequest, ChatResponse

from app.services.chat_service import answer_sql_question
from app.services.rag_service import generate_rag_answer

router = APIRouter(tags=["Business Assistant"])


@router.post(
    "/chat",
    response_model=ChatResponse
)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db)
):
    # 1. Validate dataset
    dataset = db.get(Dataset, payload.dataset_id)

    if dataset is None:
        raise HTTPException(
            status_code=404,
            detail="Dataset not found"
        )

    # 2. Try deterministic SQL analytics first
    result = answer_sql_question(
        dataset,
        payload.question,
        db
    )

    # 3. Route unsupported numerical/business questions to RAG
    if result is None:
        try:
            result = generate_rag_answer(
                question=payload.question,
                top_k=4
            )

        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail=f"RAG generation failed: {str(error)}"
            )

    # 4. Persist interaction in PostgreSQL
    try:
        chat_log = ChatLog(
            dataset_id=dataset.id,
            question=payload.question,
            answer=result["answer"],
            route_used=result["route_used"],
            sources=result.get("sources", [])
        )

        db.add(chat_log)
        db.commit()

    except Exception:
        db.rollback()

        raise HTTPException(
            status_code=500,
            detail="Failed to save chat history"
        )

    # 5. Return response
    return result
