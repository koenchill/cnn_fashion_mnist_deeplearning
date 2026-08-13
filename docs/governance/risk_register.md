# Risk register (selected)

| ID | Risk | Treatment | Residual | Expiry |
|---|---|---|---|---|
| AI-01 | Shirt misclassification / overclaimed accuracy | Disclose in intended use and README; no safety-critical use | Medium | 2026-11-01 |
| AI-02 | OOD images still labeled as a garment | Closed 10-class output; no “unknown” class | Medium | 2026-11-01 |
| AI-03 | Adversarial pixels change the label | Input bounds only; no adversarial training | Medium | 2026-11-01 |
| CYB-01 | Unauthenticated public `/predict` | Fail-closed production auth | Low if prod env is used | 2026-11-01 |
| CYB-02 | Dependency CVEs (especially TensorFlow in runtime images) | CI pip-audit + Trivy fs on `backend/requirements.txt`; Trivy image CRITICAL on the serving image | Medium | 2026-11-01 |
| CYB-03 | Compose nginx uses HTTP upstream | Network isolation on Docker bridge; TLS at edge | Low for lab | 2026-11-01 |
| GOV-01 | Readers infer FedRAMP/NIST certification | Explicit non-claims + tests | Low | 2026-11-01 |
