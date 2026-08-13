# NIST AI RMF profile (selected outcomes)

| Field | Value |
|---|---|
| System | Fashion-MNIST CNN classification |
| Profile type | Selected-outcome mapping |
| Claim language | This project is **mapped to selected NIST AI RMF 1.0 outcomes**. It does **not** claim NIST certification or endorsement. |

## Govern

| Outcome | Project control |
|---|---|
| Policies and accountability | `intended_use.md`, `raci.md` |
| Risk process | `risk_register.md` |
| Honest claims | Docs forbid certification / ATO language; tests check those phrases |

## Map

| Outcome | Project control |
|---|---|
| Context | Ten Fashion-MNIST garment classes; educational/demo API |
| Categorization | Low physical harm in demo context; higher abuse risk if `/predict` is public |
| Dependencies | Fashion-MNIST, TensorFlow/Keras (train/export), tflite-runtime (serve), FastAPI, nginx |
| Risks | Misclassification (especially Shirt), overclaim, API abuse, vulnerable deps |
| Impacts | Wrong label; service abuse; no safety-critical use |

## Measure

| Outcome | Project control |
|---|---|
| Baseline metrics | Notebook test accuracy / TFLite size / Shirt F1 |
| TEVV | `tests/` unit, contract, security, integration |
| Security measurement | SAST, SCA, DAST, join-smoke in `ci-security.yml`; Helm/Terraform in `iac.yml` |
| Input/output policy | Upload validation + closed labels |

## Manage

| Outcome | Project control |
|---|---|
| Risk response | Fail-closed production config; allowlist with expiry; residual register |
| Monitoring | Predict audit without pixels; `/health` liveness and `/ready` interpreter probes |
| Rollback | Git + image tags; model file is replaceable under `backend/artifacts/` |
| Retirement | Stop serving; delete artifacts and tokens |

Selected FedRAMP-like families that support these outcomes are listed in `fedramp_control_mapping.md`. Alignment is a mapping exercise, not an authorization.
