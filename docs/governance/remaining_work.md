# Remaining work (account-gated)

In-repo hardening phases **P0–P26** are implemented as code and drafts. This file lists what is **left** because it needs a real AWS account, DNS, or registry. It is **not** a FedRAMP authorization or NIST certification.

## Do not do in this repository until those exist

| Item | Why it waits |
|---|---|
| `terraform apply` / Helm install / Argo sync | Unique buckets, account, real hosts |
| Redis or a shared rate-limit store | Needs a datastore you operate |
| WAF / ALB | Needs a real edge in AWS |
| Human OIDC/SSO | This API uses a workload token |
| Cosign signing of pushed images | Needs GHCR/ECR digests |
| Kyverno **Enforce** on a live cluster | Review the Audit policy first; `clusterpolicy-enforce.yaml` is a draft |
| Central logs/metrics product | `/metrics` is an up-gauge; CloudWatch groups are Terraform-only |
| Real IRSA for `/predict` | IRSA here is S3 model pull only |

Local `docker-compose.nginx.yml` stays the development golden path.
