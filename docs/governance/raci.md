# RACI (selected)

| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Model training / TFLite export | Developer | AI system owner | Reviewer | Operators |
| API/UI changes | Developer | Application owner | Security reviewer | Users |
| Production env (`APP_ENV`, token, CORS, hosts) | Operator | Application owner | Security | Users |
| SCA allowlist entries | Developer | Security reviewer | Owner | CI |
| CI gates (SAST/SCA/DAST/join-smoke/IaC) | Developer | Application owner | Security | Operators |
| Residual risk acceptance | Owner | Owner | Security | Stakeholders |
| Claims (NIST / FedRAMP language) | Developer | Owner | Security | Public README |

Single-developer repos: the same person may fill several roles. Separate the **decision** (accept risk, call it production) from the **change** (code) when possible.
