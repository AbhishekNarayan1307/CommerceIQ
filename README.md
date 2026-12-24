# CommerceIQ – AI-Powered Retail Intelligence & Analytics Platform

[![Repository](https://img.shields.io/badge/GitHub-CommerceIQ-181717?logo=github)](https://github.com/AbhishekNarayan1307/CommerceIQ)

CommerceIQ is a full-stack retail analytics application that turns transaction files into dashboard metrics, customer segments, product summaries, one-week demand forecasts, and a dataset-aware business assistant. A React client calls a FastAPI service; PostgreSQL stores dataset metadata and derived records; pandas and scikit-learn process retail data; ChromaDB retrieves reference material for a Groq-backed RAG path.

## Start and stop CommerceIQ

For a first run on Windows, clone the repository, create `backend/.env` from the example, and create the external database volume once. Then start the full application with Docker Compose:

```powershell
git clone https://github.com/AbhishekNarayan1307/CommerceIQ.git
Set-Location CommerceIQ
Copy-Item backend/.env.example backend/.env
notepad backend/.env
docker volume create commerceiq_pgdata
docker compose up --build
```

Open the application at `http://localhost:3000`. To stop and remove the containers and Compose network, run:

```powershell
docker compose down
```

This preserves the external PostgreSQL volume and local bind-mounted data. Keep the volume to retain database records. The full setup, background start, log, restart, and troubleshooting commands are documented under [Run locally on Windows with PowerShell](#run-locally-on-windows-with-powershell).

## The problem and the solution

Retail transaction exports are difficult to act on without cleaning, aggregation, customer analysis, and product-level demand context. CommerceIQ provides an application workflow for uploading multiple CSV/XLSX datasets, retaining each dataset’s processed file and metadata, and running analytics against a selected dataset. It combines deterministic calculations and machine learning with a constrained natural-language interface.

The intended users are analysts, retail operators, and developers exploring a practical full-stack ML application. Business value comes from making sales and customer patterns easier to inspect, while the implementation demonstrates API design, persistence, preprocessing, model inference, retrieval, and browser integration in one deployable local system.

## Implemented capabilities

| Capability | Workflow |
| --- | --- |
| Customer segmentation | Upload cleaning produces a dataset-specific Parquet file. On first request, the API calculates per-customer Recency, Frequency, and Monetary values, applies the saved log transform, scaler, and K-Means model, then persists customer labels and RFM values in PostgreSQL. The dashboard shows segment counts and averages. |
| Sales forecasting | The user selects a product stock code. The API loads its weekly positive sales, excludes the incomplete last week, fills missing weeks with zero, builds lag, rolling, calendar, and stock-code features, then calls the saved Random Forest for the next complete week. At least eight active weeks are required. |
| Dashboard and KPIs | For a selected dataset, the API calculates gross revenue, unique invoices, identified customers, average order value, and monthly revenue series. Product summaries are also generated and persisted on first request, then shown as top products. |
| Dataset upload and management | CSV and XLSX uploads (up to 100 MB) pass through shared transaction cleaning. Clean sales and cancellations are written to per-dataset Parquet paths; dataset metadata and summary values are stored in PostgreSQL. The dataset list supports selecting among uploads. |
| SQL assistant | The assistant checks question keywords and serves a fixed set of deterministic dataset-backed answers (revenue, orders, customers, top products, and segment distribution). It does not generate arbitrary SQL. Product and segment questions use previously generated summaries. |
| RAG assistant | Questions not handled by the deterministic path are matched against Markdown files in `knowledge_base/`. Text is chunked, embedded by ChromaDB’s `DefaultEmbeddingFunction`, retrieved by similarity, and included as reference context for the configured Groq chat model. The response includes source paths. |

Assistant interactions, selected dataset, route used, answer, and source list are recorded in PostgreSQL. RAG retrieval uses the project knowledge base; it is separate from uploaded transaction files. The system prompt asks the LLM to use supplied context and report when it is insufficient, which helps ground answers but does not guarantee correctness.

## Architecture

```mermaid
flowchart LR
    U[Browser] -->|HTTP /api| FE[React + Vite bundle served by Nginx]
    FE -->|JSON and multipart requests| API[FastAPI]
    API -->|SQLAlchemy / psycopg| DB[(PostgreSQL 16)]
    API -->|Upload cleaning, Parquet reads and calculations| ML[pandas + scikit-learn and saved joblib models]
    API -->|Markdown chunks, DefaultEmbeddingFunction, similarity query| CH[(Persistent ChromaDB)]
    API -->|Retrieved context and question| GROQ[Groq chat completions]
    KB[knowledge_base/*.md] -->|Ingestion via backend/ingest_knowledge.py| CH
    API -->|Dataset-specific cleaned files| FILES[(ml/data/processed/datasets)]
    DB -->|Dataset file_path metadata| FILES
```

Docker Compose runs the `db`, `backend`, and `frontend` services. The backend waits for PostgreSQL’s health check; the frontend is built with `VITE_API_BASE_URL=http://localhost:8000/api`. A named external Docker volume stores PostgreSQL data. Dataset files and Chroma data are bind-mounted from the repository into the backend container.

## Technology stack

| Category | Technologies in the repository | Role |
| --- | --- | --- |
| Frontend | React 18, Vite, React Router, Axios, Recharts, React Markdown, Tailwind CSS, Lucide React | Dashboard pages, charts, routing, API access, rendered assistant answers |
| Backend | Python, FastAPI, Uvicorn, Pydantic, SQLAlchemy, pandas | HTTP API, validation, preprocessing and data access |
| Database | PostgreSQL 16, psycopg, SQLAlchemy ORM | Dataset metadata, customer segments, product summaries, assistant history |
| Machine Learning | scikit-learn, NumPy, pandas, joblib | StandardScaler + K-Means segmentation; RandomForestRegressor forecast; artifact loading and inference |
| Generative AI and RAG | ChromaDB, `DefaultEmbeddingFunction`, Groq Python client | Persistent local vector retrieval and contextual response generation |
| Infrastructure and DevOps | Docker, Docker Compose, Nginx, named volume and bind mounts | Reproducible local services, frontend static serving and persistence |

## Machine learning implementation

### Customer segmentation

Training in `ml/src/train_segmentation.py` expects cleaned retail columns `InvoiceNo`, `InvoiceDate`, `CustomerID`, and `TotalPrice`. It drops rows without those values and aggregates one row per customer: Recency is days since their last invoice relative to one day after the latest transaction; Frequency is distinct invoice count; Monetary is summed `TotalPrice`. Nonpositive frequency or monetary values are excluded. The three features receive `log1p`, then `StandardScaler`, then K-Means with four clusters, `random_state=42`, and `n_init=10`. Segment names are assigned by ranking cluster-average RFM behavior, not learned labels.

The committed `ml/artifacts/metrics.json` reports 4,334 customers and silhouette score `0.33808328263654286` (about 0.3381). The training code records this score but does not show a search over candidate cluster counts; a selection procedure for four clusters is not documented. Silhouette reflects within-cluster cohesion versus separation and is not a business outcome metric. At runtime, the saved transform and cluster model are applied to each uploaded dataset; customer records and segment summaries are stored in PostgreSQL.

### Sales forecasting

`ml/src/train_forecast.py` cleans to positive quantities and nonblank stock codes, aggregates product demand by Monday-starting week, removes the incomplete final week, and retains products with at least eight active weeks. Missing weeks are filled with zero. The target is weekly `Quantity`; features are `lag_1`, `lag_2`, `lag_4`, previous-four-week rolling mean, month, ISO week number, and training-derived normalized stock-code frequency encoding. A chronological split uses the first 80% of unique weeks for training; the remaining weeks are test data.

The selected model is `RandomForestRegressor(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1)`. The baseline predicts the previous week (`lag_1`). Saved evaluation values are baseline MAE 35.9049 / RMSE 120.7828 and Random Forest MAE 38.5197 / RMSE 112.2857, with cutoff date 2011-09-26. Thus the saved model has lower RMSE but higher MAE than this baseline. The values describe the recorded holdout evaluation, not a guarantee for new datasets. The API produces a direct one-week forecast for a selected stock code and clips negative predictions to zero.

## Data and persistence

The SQLAlchemy models define four entities: `Dataset` (uploaded filename, processed path, row counts, gross revenue, status and timestamp), `CustomerSegment` (dataset/customer unique pair and RFM/label), `ProductSummary` (dataset/stock code unique pair and aggregate metrics), and `ChatLog` (dataset, question, answer, route, sources and timestamp). The three child records reference `datasets.id` with cascading deletion. Dataset-specific Parquet files hold cleaned transaction rows and cancellations; PostgreSQL stores their path and derived relational summaries. PostgreSQL data is persisted in external volume `commerceiq_pgdata`; processed dataset files and Chroma persistence are repository bind mounts in Compose.

## API reference

Interactive API documentation is served by FastAPI at `/docs`.

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/api/health` | Reports database connectivity and whether both model bundles loaded (`ok` or `degraded`) |
| GET | `/api/datasets` | List uploaded dataset records |
| POST | `/api/upload` | Upload and clean a CSV or XLSX dataset |
| GET | `/api/analytics/overview?dataset_id={id}` | Dataset KPIs and monthly revenue series |
| GET | `/api/products/top?dataset_id={id}&limit={n}` | Generate/read product summaries and return top products (limit 1–100, default 5) |
| GET | `/api/customers/segments?dataset_id={id}` | Generate/read customer-level segments and return aggregate segment metrics |
| POST | `/api/ml/forecast` | Predict next-week demand for one `stock_code` and `dataset_id` |
| POST | `/api/chat` | Route a question to deterministic analytics or RAG and persist the interaction |

## Repository layout

```text
CommerceIQ/
├── backend/
│   ├── app/
│   │   ├── core/              # SQLAlchemy engine and session dependency
│   │   ├── models/            # Dataset, segment, product and chat ORM models
│   │   ├── routers/           # HTTP route handlers
│   │   ├── schemas/           # Pydantic request/response contracts
│   │   ├── services/          # Deterministic assistant and RAG logic
│   │   └── main.py            # FastAPI setup, model loading, health route
│   ├── Dockerfile             # Backend image build
│   ├── requirements.txt       # Python dependencies
│   ├── .env.example           # Safe variable-name template
│   └── ingest_knowledge.py    # Knowledge-base ingestion entry point
├── frontend/
│   ├── src/{api,components,contexts,hooks,pages}/
│   ├── package.json           # Frontend scripts and dependencies
│   ├── Dockerfile             # Vite build + Nginx runtime
│   └── nginx.conf             # SPA fallback routing
├── ml/
│   ├── src/                   # Preprocessing, training and prediction modules
│   └── artifacts/             # Trained joblib bundles and recorded metrics
├── knowledge_base/            # Markdown material ingested for RAG
├── docker-compose.yml         # db, backend and frontend services
├── .dockerignore
└── README.md
```

`ml/data/` is used for input and processed datasets and is intentionally excluded from Git. Runtime Chroma files under `backend/storage/` are also ignored. Model artifacts in `ml/artifacts/` are included and loaded by the API at startup.

## Run locally on Windows with PowerShell

### Prerequisites

- Docker Desktop running with Linux containers
- Git
- Access to this GitHub repository

### Setup and start

```powershell
git clone https://github.com/AbhishekNarayan1307/CommerceIQ.git
Set-Location CommerceIQ

# Create backend/.env from the tracked template, then edit its values.
Copy-Item backend/.env.example backend/.env
notepad backend/.env

# Compose declares this as an external volume, so create it once on a fresh machine.
docker volume create commerceiq_pgdata

docker compose up --build
```

Set `GROQ_API_KEY` and `GROQ_MODEL` in `backend/.env` to use the RAG fallback. Obtain a valid key and model name from your Groq account; the repository does not define a default model. The SQL-backed deterministic answer path does not require Groq, while an unmatched question will return an error if Groq settings are absent. Never commit `.env` files; `.gitignore` excludes `backend/.env` and `frontend/.env`. Do not paste secrets into issue reports.

### Local URLs

| Service | URL |
| --- | --- |
| Frontend | `http://localhost:3000` |
| Backend | `http://localhost:8000` |
| FastAPI Swagger UI | `http://localhost:8000/docs` |
| Health check | `http://localhost:8000/api/health` |

The health endpoint checks PostgreSQL and whether both joblib models loaded. A `degraded` status indicates one or both checks failed.

### Compose commands

Run these from the repository root:

```powershell
# Start in the foreground and build images
docker compose up --build

# Start in the background
docker compose up -d

# Show service state
docker compose ps

# Follow all service logs
docker compose logs -f

# Follow backend logs (Compose service name: backend)
docker compose logs -f backend

# Rebuild and start in the background
docker compose up --build -d

# Restart services
docker compose restart

# Stop and remove containers and the Compose network
docker compose down
```

`docker compose down` removes containers and the network but preserves the external `commerceiq_pgdata` volume and repository bind-mounted files. Do not remove the database volume as routine cleanup: deleting it destroys persisted PostgreSQL records. The external volume is not removed by `docker compose down`.

## Environment variables

| Variable | Purpose | Required |
| --- | --- | --- |
| `GROQ_API_KEY` | Authenticates Groq chat completion calls in the RAG path | Required for RAG; not for deterministic SQL-backed responses |
| `GROQ_MODEL` | Groq model identifier passed to chat completions | Required for RAG; no repository default is specified |
| `DATABASE_URL` | SQLAlchemy PostgreSQL connection string; Compose overrides it to connect to service `db` | Set by Compose for the Docker backend; local backend runs need a reachable PostgreSQL URL |
| `PORT` | Uvicorn listen port inside backend container; Compose sets it to `8000` | Set by Compose |
| `VITE_API_BASE_URL` | Frontend API base URL; Compose sets the Vite build argument to `http://localhost:8000/api` | Set by Compose at image build |

Safe template (replace placeholders locally; do not use them as working credentials):

```dotenv
GROQ_API_KEY=replace_with_your_key
GROQ_MODEL=replace_with_a_model_id_from_your_account
```

PostgreSQL credentials, database name, and host are currently configured directly in `docker-compose.yml` (`postgres` / `commerceiq`, service host `db`). They are development configuration, not environment variables in this repository. Avoid treating those values as production credentials.

## Screenshots

The screenshots below show the main CommerceIQ workflows using the sample retail dataset.

**Dashboard overview** — revenue, order and customer KPIs, plus monthly sales trends.

![CommerceIQ dashboard overview](docs/screenshots/dashboard.png)

**Customer segmentation** — RFM segment distribution, value comparison and customer metrics.

![CommerceIQ customer segmentation](docs/screenshots/segments.png)

**Weekly demand forecasting** — a product-level forecast alongside recent demand history.

![CommerceIQ weekly demand forecast](docs/screenshots/forecast.png)

**Dataset upload** — upload and process a retail spreadsheet, with a summary of the result.

![CommerceIQ dataset upload and processing](docs/screenshots/datasets.png)

**AI assistant** — ask dataset questions and retail strategy questions in one interface.

![CommerceIQ AI assistant](docs/screenshots/assistant.png)

## Troubleshooting

| Symptom | Checks and actions |
| --- | --- |
| Containers do not start | Confirm Docker Desktop is running, then inspect `docker compose ps` and `docker compose logs -f`. Ensure the external volume exists with `docker volume ls`. |
| Port conflict | Ports 3000, 8000, or 5433 are already in use. Stop the conflicting process or adjust the host-side port mapping in Compose before starting. |
| Backend cannot connect to the database | In Compose the backend must use host `db` and port `5432`, not `localhost`. Wait for the `db` health check and inspect `docker compose logs db backend`. |
| Database startup/connection failure | Check `docker compose ps`, `docker compose logs db`, and that the external `commerceiq_pgdata` volume exists. Preserve the volume when troubleshooting persistent records. |
| Missing environment variables | Check `backend/.env` exists and contains `GROQ_API_KEY` and `GROQ_MODEL` for RAG. Restart the backend after editing. Do not share the values in logs or screenshots. |
| Dataset upload fails | Confirm CSV/XLSX format, file size at or below 100 MB, and columns used by preprocessing: `InvoiceNo`, `StockCode`, `Description`, `CustomerID`, `Quantity`, and `UnitPrice`. Downstream analytics also need `InvoiceDate`. Inspect `docker compose logs -f backend` for validation details. |
| Frontend cannot reach API | Confirm the frontend is at port 3000 and backend at 8000, check `http://localhost:8000/api/health`, and inspect backend logs. Rebuild after changing the Vite build-time API URL. |
| Changes are not reflected after a build | Run `docker compose up --build -d`, then `docker compose logs -f backend frontend`. |

## Potential improvements

These are possible future enhancements, not current features: configurable cluster-count selection with per-dataset validation; broader forecasting backtests and product-level reporting; generated, parameterized SQL with strict read-only controls; API authentication and upload quotas; and migrations for managed schema evolution. No cloud deployment is documented; Docker Compose is the supported local workflow.
