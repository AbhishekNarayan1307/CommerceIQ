from app.core.database import Base, engine
from app.models import (
    Dataset,
    CustomerSegment,
    ProductSummary,
    ChatLog
)

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")