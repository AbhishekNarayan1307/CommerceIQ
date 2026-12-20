# CommerceIQ — Interview Notes

## 1. Project in 60 seconds

CommerceIQ is a locally runnable retail intelligence application. It accepts transaction CSV/XLSX files, cleans them into dataset-specific Parquet files, and exposes dashboard KPIs, customer segments, product aggregates, and next-week product demand estimates. A React UI calls a FastAPI backend; PostgreSQL stores dataset metadata and derived records. Saved scikit-learn models provide RFM/K-Means segmentation and Random Forest forecasting. The assistant routes a limited set of numeric questions to deterministic data access and other questions to Markdown-backed RAG using ChromaDB and Groq.

The problem is that raw retail exports need cleaning and analysis before they can inform customer and inventory decisions. The application brings preprocessing, persistence, inference, and presentation together rather than leaving the work in notebooks.

## 2. Architecture and engineering decisions

| Choice | What the code implements | Rationale: stated vs engineering explanation |
| --- | --- | --- |
| FastAPI | Typed request/response schemas, routers, dependency-injected DB sessions, `/docs`, and health route | No explicit historical selection rationale is recorded. Engineering rationale: it provides a compact Python API and integrates directly with pandas and scikit-learn. |
| React + Vite | Routed dashboard pages, Axios client, charts with Recharts; production bundle served by Nginx | No explicit rationale is recorded. Engineering rationale: component UI and client routing suit an interactive dashboard. |
| PostgreSQL | SQLAlchemy entities for datasets, segments, product summaries, and chat logs | The code requires relational dataset ownership and uniqueness constraints. PostgreSQL also provides durable transactional records. |
| Docker Compose | `db`, `backend`, and `frontend` services; DB health-based dependency; named DB volume and file bind mounts | Compose is the repository’s local multi-service runtime. It gives the backend the service DNS name `db` and keeps DB persistence separate from containers. |
| ChromaDB + RAG | Persistent collection `commerceiq_knowledge`, default embedding function, top-four retrieval, supplied context | The assistant needs relevant project knowledge in addition to structured dataset metrics. The code does not name a specific embedding model. |
| Groq | `Groq` client calls configured chat model with retrieved chunks and grounding instructions | No explicit historical provider rationale is documented. Engineering explanation: it supplies the chat completion used after local retrieval; API key and model are configured externally. |

Flow: browser → React/axios → FastAPI router. FastAPI reads/writes PostgreSQL through SQLAlchemy, reads dataset Parquet from mounted storage, and loads `ml/artifacts/*.joblib` during startup. RAG uses Chroma persistence on disk, then sends question plus retrieved context to Groq. The browser receives answer and sources.

## 3. Machine learning decisions

### Customer segmentation

- **Business problem:** summarize customer purchasing behavior into actionable groups.
- **Data and preprocessing:** cleaned transaction fields `InvoiceNo`, `InvoiceDate`, `CustomerID`, `TotalPrice`; remove rows missing these; aggregate customer RFM. Recency uses one day after the latest transaction as snapshot. Frequency is distinct invoice count; Monetary is summed total price. Keep positive Frequency and Monetary.
- **Model:** `StandardScaler` after `numpy.log1p`, then scikit-learn `KMeans`. Saved inference bundle contains scaler, K-Means model, label map, and feature names. Labels (Champions, Loyal Customers, Recent Low-Value, Hibernating) are assigned by ranking cluster means, not trained as targets.
- **Why RFM / K-Means:** no historical rationale is explicitly recorded. Engineering explanation: RFM compresses transaction history into interpretable value/engagement dimensions; K-Means is a straightforward unsupervised partitioner for numeric scaled features. It assumes roughly compact clusters and can be sensitive to outliers and the chosen `k`.
- **Training configuration:** `n_clusters=4`, `random_state=42`, `n_init=10`; no explicit `max_iter` override in the script, so the installed scikit-learn default applies (exact artifact version/default not recorded here). Scaling is `StandardScaler` on log-transformed features.
- **Cluster selection:** four is hard-coded. No tested candidate-k comparison or selection rationale is saved; do not claim elbow or silhouette optimization.
- **Recorded result:** `metrics.json` says 4,334 customers, silhouette `0.33808328263654286` (~0.3381). The artifact does not identify the dataset version or evaluation split. Silhouette measures relative cohesion/separation from -1 to 1; it is not a business lift metric.
- **Application flow:** `/api/customers/segments` calculates RFM for the selected uploaded dataset, applies saved scaler/model and stores customer records per dataset in PostgreSQL. Important limitation: the model was trained on a particular cleaned dataset; generalization to other retail distributions is not established by the saved metric.

### Sales forecasting

- **Business problem:** estimate next-week demand by product stock code for planning.
- **Data and target:** positive `Quantity` grouped per `StockCode` and Monday-starting week. Product series need at least 8 active weeks; incomplete final calendar week is excluded; missing weeks become zero. Target is weekly `Quantity`.
- **Features:** prior weekly demand `lag_1`, `lag_2`, `lag_4`; prior-four-week rolling mean; month; ISO week number; stock code normalized frequency learned from training weeks (unseen inference code maps to zero).
- **Model and parameters:** `RandomForestRegressor(n_estimators=200, max_depth=10, random_state=42, n_jobs=-1)`. No feature scaling. A naive baseline predicts `lag_1`. Engineering rationale (not documented historical fact): tree ensembles handle nonlinear interactions among lag and calendar features with little scaling preparation.
- **Evaluation:** chronological split across unique weeks: first 80% train, remaining 20% test. The saved cutoff is `2011-09-26`. Exact sample counts are unavailable in the checked metric JSON.

| Holdout metric | Naive lag-1 baseline | Random Forest | Interpretation |
| --- | ---: | ---: | --- |
| MAE | 35.9049 | 38.5197 | Mean absolute quantity error is worse for RF (higher). |
| RMSE | 120.7828 | 112.2857 | RF reduces squared-error-sensitive error, suggesting fewer/lower large misses overall. |

Values are from `ml/artifacts/metrics.json`; no units beyond the target’s transaction quantity are specified. The API forecasts one step only, clips negative values to zero, and rejects products with fewer than eight active weeks. Limits: one historical cutoff, no reported per-product or seasonal breakdown, and no evidence of performance on newly uploaded datasets.

## 4. RAG and SQL assistant

- **RAG path:** `backend/ingest_knowledge.py` ingests Markdown below `knowledge_base/`. `rag_service.py` normalizes runs of 3+ newlines, chunks by up to 1,000 characters with 150-character overlap (preferring a newline in the latter half), and batches upserts by 100. Deterministic IDs are based on source, chunk index, and content hash. ChromaDB `PersistentClient` stores the `commerceiq_knowledge` collection under `backend/storage/chroma` and uses `DefaultEmbeddingFunction`; no model name is stated in the application code.
- **Retrieval and generation:** question text is embedded by the collection function; the four nearest chunks (or fewer when the collection is smaller) are assembled with source paths. The configured Groq chat model gets the question and context, with instructions to use only context and admit missing information. Sources are returned and question/answer/route/source list are logged in PostgreSQL.
- **Why retrieval:** RAG supplies project-specific material at answer time rather than relying only on model parameters. Retrieval can improve grounding but does not eliminate hallucination; poor or missing chunks remain a limitation.
- **SQL path:** despite the route label `sql`, this is not natural-language-to-SQL generation. `answer_sql_question` matches keywords and runs fixed code paths: revenue from dataset metadata; invoice/customer counts from Parquet; top products and segment aggregates from PostgreSQL. Business knowledge intents and unsupported numerical questions fall through to RAG. Product/segment answers require their summaries to have been generated first.
- **Safeguards and limits:** dataset ID is validated and question length constrained by Pydantic; fixed analytics queries avoid arbitrary SQL execution. The RAG system prompt treats document contents as reference rather than instructions. There is no assistant authentication or general SQL sandbox visible in these routes.

## 5. Important parameters and metrics

| Area | Parameter/value | Meaning / evidence |
| --- | --- | --- |
| Segmentation | RFM features: Recency, Frequency, Monetary | Days since last purchase, distinct invoices, summed spend; training script |
| Segmentation | `log1p` + `StandardScaler` | Compress skew, then standardize; training and inference code |
| Segmentation | `n_clusters=4`, `random_state=42`, `n_init=10` | Saved K-Means training configuration |
| Segmentation | 4,334 customers; silhouette 0.33808328263654286 | Recorded artifact metric; no selection sweep recorded |
| Forecast | Target `Quantity`; 7 listed features | `train_forecast.py` |
| Forecast | minimum 8 active weeks; chronological 80/20 | Data eligibility and split configuration |
| Forecast | 200 trees, depth 10, seed 42, all cores | Random Forest parameters |
| Forecast | cutoff 2011-09-26 | Recorded holdout boundary |
| Forecast | baseline MAE/RMSE 35.9049/120.7828; RF 38.5197/112.2857 | Saved `metrics.json`; RF tradeoff noted above |
| RAG | 1,000-character chunk, 150 overlap, batch 100, top-k 4 | `rag_service.py` constants and call |
| Upload | CSV/XLSX; 100 MB maximum | `upload.py` |
| API runtime | Backend port 8000; frontend 3000; DB host port 5433 → container 5432 | Compose mappings |
| Database | PostgreSQL 16 Alpine; external volume `commerceiq_pgdata` | Compose configuration |
| Groq | `GROQ_API_KEY`, `GROQ_MODEL`; no default model ID | Environment lookup in RAG service |
| Health | DB connection + exactly two model bundles required for `ok` | `/api/health` implementation |

Unavailable or unverified: forecasting split row counts; per-product metrics; cluster-count search; metrics on user-uploaded datasets; exact default embedding model; exact training dataset provenance/version; and explicit historical rationale for technology/model choices.

## 6. Engineering challenges and solutions visible in the code

| Concern | Implemented response | Limitation to mention |
| --- | --- | --- |
| Container service communication | Compose sets backend `DATABASE_URL` to `db:5432` and waits for PostgreSQL health check; frontend build points to host API at port 8000. | The external DB volume must exist before first Compose start. Docker runtime could not be exercised in this environment. |
| Multiple datasets and file persistence | Each upload gets a DB ID and a distinct `ml/data/processed/datasets/{id}` directory; DB child records are scoped by dataset ID. | Files are bind-mounted from the checkout and are not stored inside PostgreSQL. |
| Model loading | FastAPI lifespan loads both joblib artifacts once into `app.state.models`; health reports degraded if either fails. | Artifact/library compatibility is required; no fallback model is supplied. |
| Repeatable derived summaries | Segment/product data are generated only if no rows currently exist for that dataset, then read from PostgreSQL. | Re-upload/update invalidation or recomputation workflow is not implemented. |
| RAG updates and persistence | Source chunks are removed before re-ingestion; content-derived deterministic IDs are upserted to persistent Chroma. | There is no exposed ingestion API; ingestion is a backend script. |
| Frontend/API integration | Axios uses the Vite build-time `VITE_API_BASE_URL`; Compose passes the API URL during image build. | Changing it requires rebuilding the frontend image. |

## 7. Interview questions to prepare

1. **Why use K-Means for customer segmentation?** — It partitions numeric scaled RFM vectors; explain simplicity and interpretability, then acknowledge fixed `k`, outlier sensitivity, and distribution assumptions.
2. **What does silhouette score measure?** — For each point, compares within-cluster distance with nearest alternative-cluster distance; values near 1 indicate clearer separation, around 0 overlap, below 0 possible misassignment.
3. **Why RFM?** — Recency, transaction frequency, and spend provide compact purchase-behavior signals directly computable from invoices.
4. **How was the optimal cluster count selected?** — The code hard-codes four; no optimal-k experiment is present. A future defensible step is comparing candidate k with silhouette plus business interpretability/stability.
5. **Why log-transform and scale RFM?** — Monetary/frequency can be skewed and raw units differ; `log1p` reduces skew, `StandardScaler` prevents magnitude dominating Euclidean distances.
6. **Why is the silhouette score not enough?** — It is geometric, not a business KPI; validate segments for stability, actionability, and downstream campaign outcomes.
7. **Why PostgreSQL?** — Dataset ownership and derived records are relational, with foreign keys, unique dataset/customer and dataset/stock-code pairs, and transactional writes.
8. **Why FastAPI?** — Python endpoint layer with schemas and API docs; it also calls the same Python data/ML stack. State this as engineering rationale because code does not document a historical decision.
9. **How does the forecast work?** — Weekly per-product series, lag/rolling/calendar features, Random Forest predicts next week; compare against last-week naive baseline.
10. **What do the forecast metrics say?** — RF MAE is worse (38.52 vs 35.90), RMSE is better (112.29 vs 120.78); performance is mixed and comes from one chronological holdout.
11. **What are forecast limitations?** — One-step horizon, minimum history, one saved evaluation cutoff, no uncertainty interval, and external-dataset generalization unknown.
12. **How does RAG reduce hallucination risk?** — Retrieve relevant knowledge-base chunks and provide them as context with an instruction to answer only from context; it reduces unsupported answers but cannot guarantee truth.
13. **What is an embedding here?** — A numeric representation used by Chroma’s configured embedding function so semantic similarity can retrieve chunks; the code does not name its model.
14. **Why ChromaDB?** — The implementation uses its persistent local client, collection, embedding function, upsert, and similarity query; no historical vendor comparison is documented.
15. **How are SQL and RAG selected?** — Keyword-based deterministic handlers answer supported dataset metrics; knowledge-intent or unmatched queries reach RAG. No arbitrary SQL is generated.
16. **How does Compose connect services and preserve data?** — Compose DNS gives backend the `db` hostname; a health check gates startup; external named volume stores PostgreSQL data, with dataset and Chroma files bind-mounted.
17. **How are multiple datasets separated?** — Dataset DB ID identifies its file path and scopes segment/product/chat rows through `dataset_id`; uploaded files are saved under separate ID directories.

