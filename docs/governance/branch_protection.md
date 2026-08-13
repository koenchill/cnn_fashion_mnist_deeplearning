# Branch protection contract

This is a **repository policy**, not a GitHub Enterprise setting export and not a FedRAMP authorization or NIST certification.

Protect `main` and `dev` so these required status checks must pass before merge. Names match the live workflow job `name:` fields.

| Workflow | Required job names |
|---|---|
| `.github/workflows/ci-security.yml` | `sast`, `sca`, `dast`, `join-smoke` |
| `.github/workflows/iac.yml` | `helm-lint`, `terraform-plan` |
| `.github/workflows/qa.yml` | `pytest` |

Recommended but not required until image builds are cheap on every PR: `sca-runtime-image`, `sca-frontend-image`, `dast-production`.

Do not grant `id-token: write` or deploy credentials to these workflows. Do not apply the inactive drafts under `infra/github/workflows/`.
