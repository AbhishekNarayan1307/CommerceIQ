
from pathlib import Path

import pandas as pd

from sqlalchemy import func
from sqlalchemy.orm import Session

from fastapi import HTTPException

from app.models import Dataset, ProductSummary, CustomerSegment


def answer_sql_question(
    dataset: Dataset,
    question: str,
    db: Session
):
    question = question.lower().strip()
        # Business knowledge questions should use RAG
    knowledge_intents = [
        "retain",
        "retention",
        "at-risk",
        "at risk",
        "win-back",
        "win back",
        "churn",
        "campaign",
        "recommendations",
        "recommend",
        "strategy",
        "strategies",
        "loyalty",
        "playbook",
        "engage customers"
    ]

    if any(intent in question for intent in knowledge_intents):
        return None



    # 1. Revenue questions
    if any(word in question for word in [
        "revenue", "sales", "turnover"
    ]):
        revenue = float(dataset.gross_revenue or 0)

        return {
            "answer": f"Total gross revenue is {revenue:,.2f}.",
            "route_used": "sql",
            "sources": ["datasets.gross_revenue"]
        }

    # 2. Order questions
    elif any(word in question for word in [
        "order", "orders", "invoice", "invoices"
    ]):
        df = pd.read_parquet(
            dataset.file_path,
            columns=["InvoiceNo"]
        )

        total_orders = int(df["InvoiceNo"].nunique())

        return {
            "answer": f"Total unique orders: {total_orders:,}.",
            "route_used": "sql",
            "sources": ["cleaned_sales.parquet:InvoiceNo"]
        }

    # 3. Customer questions
    elif any(word in question for word in [
        "customer", "customers", "buyers"
    ]):
        df = pd.read_parquet(
            dataset.file_path,
            columns=["CustomerID"]
        )

        total_customers = int(
            df["CustomerID"].nunique()
        )

        return {
            "answer": (
                f"Total unique identified customers: "
                f"{total_customers:,}."
            ),
            "route_used": "sql",
            "sources": ["cleaned_sales.parquet:CustomerID"]
        }

    # 4. Top product questions
    elif "product" in question or "products" in question:
        products = (
            db.query(ProductSummary)
            .filter(ProductSummary.dataset_id == dataset.id)
            .order_by(ProductSummary.total_revenue.desc())
            .limit(5)
            .all()
        )

        if not products:
            raise HTTPException(
                status_code=409,
                detail="Generate product summaries first using GET /api/products/top."
            )

        answer = "Top 5 products by revenue:\n"

        for index, product in enumerate(products, start=1):
            answer += (
                f"\n{index}. {product.stock_code} - "
                f"{product.description or 'Unknown'}: "
                f"{float(product.total_revenue):,.2f}"
            )

        return {
            "answer": answer,
            "route_used": "sql",
            "sources": ["product_summaries"]
        }

    # 5. Customer segmentation questions
    elif "segment" in question or "champion" in question:
        segments = (
            db.query(
                CustomerSegment.segment_label,
                func.count(CustomerSegment.id).label("count"),
                func.avg(CustomerSegment.monetary).label("avg_monetary")
            )
            .filter(CustomerSegment.dataset_id == dataset.id)
            .group_by(CustomerSegment.segment_label)
            .all()
        )

        if not segments:
            raise HTTPException(
                status_code=409,
                detail="Generate customer segments first using GET /api/customers/segments."
            )

        answer = "Customer segment distribution:\n"

        for segment in segments:
            answer += (
                f"\n{segment.segment_label}: "
                f"{segment.count} customers, "
                f"average monetary value "
                f"{float(segment.avg_monetary):,.2f}"
            )

        return {
            "answer": answer,
            "route_used": "sql",
            "sources": ["customer_segments"]
        }

    # 6. Unsupported numerical question
    return None
