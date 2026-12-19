# CommerceIQ

CommerceIQ is a retail analytics application with a React dashboard, a FastAPI backend, and machine learning workflows for customer segmentation and demand forecasting. It also includes a knowledge base and an optional Groq-powered assistant.

## Project structure

- `frontend/` — React and Vite user interface
- `backend/` — FastAPI API, database integration, and assistant services
- `ml/src/` — data preprocessing, training, and prediction scripts
- `ml/artifacts/` — trained models used by the backend
- `knowledge_base/` — assistant reference material

## Run with Docker Compose

1. Create `backend/.env` with any required application settings, including `GROQ_API_KEY` if you want to use the Groq-powered assistant.
2. Start the services with `docker compose up --build`.
3. Open the frontend at `http://localhost:3000`; the API is available at `http://localhost:8000`.

The Compose file expects the external PostgreSQL volume `commerceiq_pgdata` to exist. Create it once with `docker volume create commerceiq_pgdata` before starting the services.

## Local development

Install Python packages from `backend/requirements.txt`. Install frontend packages from `frontend/` with `npm install`, then run `npm run dev`. Start the API from `backend/` with `uvicorn app.main:app --reload` after configuring the database and environment variables.

The source retail dataset and generated transaction tables are kept out of Git. Place input data under `ml/data/` and use the scripts in `ml/src/` to preprocess or train models. The trained model files in `ml/artifacts/` are included because the backend loads them at startup.
