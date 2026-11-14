# Backend structure map

Structure only — no code walkthrough. Use this as a file index and wiring sketch.

Two deployable apps:

| App | Path | Role |
|-----|------|------|
| Orchestrator | `fastapi_backend/` | Auth, pre-flight, routing, policies, providers, admin APIs |
| Intent classifier | `intent_classifier_service/` | HTTP microservice: text → intent label |

Shared taxonomy also lives under `fastapi_backend/intent_taxonomy/` (and repo-level `intent_taxonomy/` when used by the classifier).

---

## How they link (high level)

```text
Browser / Admin UI
        │
        ▼
   Kong / WAF
        │
        ▼
fastapi_backend (app/main.py)
        │
        ├── /api/v1/ai/*          → api/ai.py → services/ai_request_service.py
        ├── /api/v1/admin/*       → api/admin/* → services/* → repositories/* → models/*
        ├── /api/v1/governance/*  → api/governance.py
        └── /api/health           → api/health.py
                │
                │  HTTP POST /classify
                ▼
intent_classifier_service (app/main.py)
                │
                └── cache → rules → NLI → heuristic → intent label
                │
                ▼
        back to ai_request_service (Phase A)
                │
                ▼
        intent_cache_service.resolve_intent → service_id
                │
                ▼
        infrastructure/ai_provider/* (Ollama / OpenAI / …)
```

**Layer rule inside FastAPI:**

```text
api/  →  services/  →  repositories/  →  models/ (Postgres)
                ↘  infrastructure/ (Redis, HTTP clients, NLP)
                ↘  core/ (config, auth, middleware, errors)
```

---

## `fastapi_backend/` — all files

### Root / packaging

| File | Notes |
|------|--------|
| `main.py` | Thin entry (often points at `app.main`) |
| `app/main.py` | App factory, lifespan, router mount, `app.state` wiring |
| `Dockerfile` | Image build |
| `requirements.txt` | Runtime deps |
| `requirements-heavy.txt` | Heavy/ML-ish deps |
| `.env.example` | Env template |
| `alembic.ini` | Migration tool config |
| `quotas.yaml` | Tenant quota source of truth |
| `policies.yaml` | Local policy fallback / seed-style config |
| `taxonomy.yaml` | Taxonomy-related config |
| `body.txt` | Misc / scratch |

### `app/api/` — HTTP doors

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `ai.py` | Chat / AI request + file upload |
| `dependencies.py` | Shared FastAPI `Depends` helpers |
| `governance.py` | Governance endpoints |
| `health.py` | Health checks |
| `admin/__init__.py` | Admin package |
| `admin/intent_mappings.py` | Intent ↔ service CRUD + cache reload |
| `admin/services.py` | AI services admin |
| `admin/policies.py` | Policies admin |
| `admin/metrics.py` | Metrics admin |
| `admin/security_patterns.py` | Prompt-security patterns admin |
| `admin/security_events_admin.py` | Security events admin |
| `admin/quotas_admin.py` | Quotas admin |
| `admin/gateway_plugins.py` | Kong plugin admin bridge |
| `admin/log_retention.py` | Log retention admin |

### `app/services/` — business orchestration

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `ai_request_service.py` | Main AI pipeline (pre-flight → provider) |
| `prompt_security_service.py` | Jailbreak / injection scan |
| `content_inspector_service.py` | PII → sensitivity upgrade |
| `output_guard_service.py` | Outbound PII redaction |
| `intent_cache_service.py` | In-memory intent → `service_id` |
| `intent_mappings_service.py` | Admin CRUD for intent mappings |
| `policy_service.py` | OPA / policy evaluation |
| `quota_service.py` | Redis token quota |
| `file_extraction_service.py` | Upload text extraction |
| `taxonomy_service.py` | Taxonomy helpers |

### `app/repositories/` — DB access

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `ai_request_repository.py` | AI request rows |
| `ai_service_repository.py` | AI services table |
| `intent_routing_repository.py` | Intent routing mappings |
| `permission_repository.py` | Tenant ↔ service permissions + audit |
| `policy_repository.py` | Governance policies |
| `policy_audit_repository.py` | Policy decision audit |
| `request_lifecycle_repository.py` | Request lifecycle events |
| `security_event_repository.py` | Security events |
| `usage_repository.py` | Usage / billing-ish records |

### `app/models/` — SQLAlchemy tables

| File | Notes |
|------|--------|
| `__init__.py` | Package exports |
| `base.py` | Declarative base |
| `ai_request.py` | `ai_requests` |
| `ai_service.py` | `ai_services` |
| `intent_routing.py` | `intent_routing` |
| `permission.py` | Permissions + permission audit |
| `governance_policy.py` | Policies |
| `security_pattern.py` | Security patterns |
| `security_event.py` | Security events |
| `request_lifecycle.py` | Lifecycle |
| `usage.py` | Usage |

### `app/schemas/` — request/response shapes

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `ai_request.py` | AI request body |
| `ai_service.py` | AI service schemas |
| `intent_mapping.py` | Intent mapping schemas |
| `policy.py` | Policy schemas |
| `security_pattern.py` | Pattern schemas |
| `provider_ollama.py` | Ollama-related shapes |
| `common.py` | Shared bits |

### `app/core/` — cross-cutting

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `config.py` | Settings / env |
| `security.py` | JWT / `get_current_user` / admin |
| `middleware.py` | Kong header / HMAC / correlation / security headers |
| `gateway_signature.py` | HMAC helpers |
| `exceptions.py` | Domain errors |
| `error_handlers.py` | HTTP error mapping |
| `logging.py` | Logging setup |
| `text_utils.py` | Normalize text, etc. |
| `vault_secrets.py` | Vault secret loading |

### `app/infrastructure/` — external systems

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `redis_client.py` | Shared Redis |
| `tenant_context.py` | ContextVars for tenant/admin |
| `db/__init__.py` | Package |
| `db/session.py` | Engine, `get_db`, `get_db_with_user` |
| `db/tenant_filters.py` | ORM tenant filters |
| `intent_classifier/__init__.py` | Package |
| `intent_classifier/client.py` | HTTP client → classifier service |
| `ai_provider/__init__.py` | Package |
| `ai_provider/ollama_client.py` | Ollama |
| `ai_provider/openai_client.py` | OpenAI |
| `nlp/__init__.py` | Package |
| `nlp/spacy_loader.py` | spaCy load/warmup |

### `app/intent_classification/` — contract with classifier

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `contract.py` | Shared labels / contract types |

### Config / taxonomy inside backend

| File | Notes |
|------|--------|
| `intent_taxonomy/intent_labels_v1.yaml` | Allowed intent labels |
| `docs/POLICY_DSL.md` | Policy DSL notes |

### Migrations / scripts / tests

| Path | Notes |
|------|--------|
| `migrations/env.py` | Alembic env |
| `migrations/script.py.mako` | Migration template |
| `migrations/README` | Migrations readme |
| `migrations/versions/a5b96c4ebf81_initial_migration_with_governance_.py` | Initial |
| `migrations/versions/c7e8f9012abc_seed_unclassified_intent_routing.py` | Seed unclassified |
| `migrations/versions/d8f1a4b27e9c_extend_ai_services_with_credentials_and_protection.py` | AI services extend |
| `migrations/versions/fb609a2f3088_fix_timezone_on_governance_policies.py` | Timezone fix |
| `scripts/create_intent_routing.sql` | SQL helper |
| `scripts/create_policy_audit_log.sql` | SQL helper |
| `scripts/migrate_taxonomy.py` | Taxonomy migration script |
| `scripts/update_service_types.sql` | SQL helper |
| `tests/__init__.py` | Tests package |
| `tests/unit/__init__.py` | Unit package |
| `tests/unit/conftest.py` | Unit fixtures |
| `tests/unit/test_ai_request_dispatcher.py` | |
| `tests/unit/test_ai_request_gemini_quota.py` | |
| `tests/unit/test_ai_request_stream_dedupe.py` | |
| `tests/unit/test_ai_service_repository.py` | |
| `tests/unit/test_ai_service_schemas.py` | |
| `tests/unit/test_content_inspector.py` | |
| `tests/unit/test_gateway_signature.py` | |
| `tests/unit/test_intent_cache.py` | |
| `tests/unit/test_policy_service_opa.py` | |
| `tests/unit/test_pre_flight_parallel.py` | |
| `tests/unit/test_submit_stream_early_sse.py` | |
| `tests/integration/conftest.py` | Integration fixtures |
| `tests/integration/test_user_journey.py` | Journey test |

---

## `intent_classifier_service/` — all files

### Root

| File | Notes |
|------|--------|
| `Dockerfile` | Image |
| `README.md` | Service readme |
| `requirements.txt` | Runtime |
| `requirements-ml.txt` | ML extras |

### `app/` — classifier runtime

| File | Notes |
|------|--------|
| `__init__.py` | Package |
| `main.py` | FastAPI app, `POST /classify`, startup |
| `config.py` | Settings |
| `schemas.py` | Request/response models |
| `taxonomy.py` | Load YAML taxonomy |
| `cache_layer.py` | Redis + in-process LRU |
| `rule_classifier.py` | Regex rules |
| `nli_classifier.py` | DistilBERT zero-shot |
| `heuristic_classifier.py` | Keyword boost |
| `llm_classifier.py` | Optional LLM path (scaffold / alt) |
| `classify_pipeline.py` | Merge rules + NLI + heuristic |

### Eval / scripts / tests / examples

| Path | Notes |
|------|--------|
| `eval/default_test.jsonl` | Eval inputs |
| `eval/default_expected_test.jsonl` | Expected |
| `eval/smoke_eval_expected.jsonl` | Smoke expected |
| `examples/few_shot.example.txt` | Example prompts |
| `scripts/requirements.txt` | Script deps |
| `scripts/benchmark_latency.py` | Latency bench |
| `scripts/evaluate_accuracy.py` | Accuracy eval |
| `scripts/run_slo_gate.py` | SLO gate |
| `tests/__init__.py` | |
| `tests/test_cache_layer.py` | |
| `tests/test_rule_classifier.py` | |

---

## Wiring cheat sheet (who talks to whom)

### Chat request path

```text
api/ai.py
  → core/middleware (Kong/HMAC)
  → core/security (JWT)
  → infrastructure/db/session (RLS session)
  → services/ai_request_service
        → prompt_security_service
        → content_inspector_service
        → infrastructure/intent_classifier/client  →  intent_classifier_service
        → intent_cache_service
        → permission_repository
        → quota_service
        → policy_service
        → ai_provider/*
        → output_guard_service
        → repositories (ai_request, usage, security_event, …)
```

### Admin intent mapping path

```text
api/admin/intent_mappings.py
  → services/intent_mappings_service
        → repositories/intent_routing_repository
        → models/intent_routing
        → intent_cache_service.force_reload  (only via /reload today)
```

### Classifier internal path

```text
intent_classifier_service/app/main.py  POST /classify
  → cache_layer
  → classify_pipeline
        → rule_classifier
        → nli_classifier
        → heuristic_classifier
  → taxonomy (YAML labels)
```

### Startup wiring (`fastapi_backend/app/main.py`)

```text
creates:
  IntentCacheService
  IntentMappingsService(cache)
  AIRequestService(…all collaborators…)
  PolicyService, QuotaService, PromptSecurityService, …
stores on:
  app.state.*
includes routers under /api and /api/v1
starts:
  intent cache background refresh (~30s)
```

---

## How to use this doc

1. Pick a feature (chat, admin mapping, classifier).
2. Find its **api/** file in the tables above.
3. Follow the cheat-sheet arrow down one layer at a time.
4. Only open the next file when a log or experiment forces you to.
