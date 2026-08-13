# Intended Use Statement

| Field | Value |
|---|---|
| System | Fashion-MNIST CNN / TFLite garment classification |
| Status | Active for local/demo serving; Kubernetes drafts are not production-ready |
| Mapped framework | Selected NIST AI RMF outcomes aligned to selected FedRAMP-like control families |

This mapping is **not** a NIST certification, FedRAMP authorization, or Agency ATO.

## Intended uses

1. Educational demonstration of a Fashion-MNIST CNN and a quantized TFLite inference API.
2. Local or docker-compose demo: FastAPI UI BFF + TFLite backend joined by nginx (`/` and `/api/` → UI).
3. Authenticated inference in production-shaped settings (`APP_ENV=production` + `API_TOKEN` on the API; the UI BFF injects the token so the browser never holds it).

## Intended users

| User | Role |
|---|---|
| Student / developer | Trains, exports TFLite, runs local API/UI |
| Reviewer | Reads metrics, QA, and governance evidence |
| Authenticated API client | Calls `POST /predict` with a clothing image |
| Operator | Sets fail-closed env, TLS, and secrets out of git |

## Prohibited uses

1. Safety-critical decisions (medical, weapons, biometric access control, legal identity).
2. Claims of real-world fashion accuracy beyond the Fashion-MNIST test split in the notebook.
3. Treating model output as an instruction-following assistant or general vision system.
4. Unauthenticated public `/predict` in production unless explicitly risk-accepted.
5. Processing prohibited content; inputs are expected to be ordinary clothing photos.
6. Claiming NIST certification, FedRAMP authorization, or “safe for any image.”

## Known limits

- Shirt is the weak class (notebook F1 about 78.8%).
- The test set was used as validation during training; reported accuracy is not a held-out production SLO.
- The model has no out-of-distribution detector. Arbitrary photos still receive one of ten labels.
