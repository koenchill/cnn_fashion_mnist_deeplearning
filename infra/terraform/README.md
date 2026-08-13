# Terraform

Cloud-agnostic root with an **AWS** module set. **Code** stays in `.tf` files. **Environment data** lives in `data/` and is never mixed into the code tree.

`cloud` in `data/*.tfvars.json` stays **empty** until you are ready to talk to AWS. Local `terraform plan` then creates no account resources; the `provision_plan` output still lists backend, frontend, and the BFF join (`/` and `/api/` → UI). Set `"cloud": "aws"` and a real `"region"` to instantiate VPC, KMS, ECR (API + frontend), EKS, S3 models, Secrets Manager, CloudWatch log groups, and GitHub OIDC roles.

Do **not** `apply` until unique state bucket names, an AWS account, and real DNS exist. Do not copy CIFAR bucket names. No long-lived AWS keys in git.

```text
infra/terraform/
├── data/{dev,prod}.tfvars.json
├── bootstrap/             # apply once: S3 state + DynamoDB lock + KMS
├── modules/
│   ├── network/
│   ├── kms/
│   ├── ecr/
│   ├── eks/
│   └── iam_github_oidc/
├── main.tf
├── variables.tf
├── provider.tf
├── output.tf
├── versions.tf
└── backend.hcl.example
```

## Plan without AWS credentials

```bash
cd infra/terraform
terraform init
terraform plan -var-file="data/dev.tfvars.json"
```

On PowerShell, quote the var-file path. CI runs the same plan in `.github/workflows/iac.yml`. The plan is outputs-only while `"cloud": ""`. Inspect `provision_plan` for backend (TFLite API), frontend (UI), join (ingress-nginx), ECR ×2, and the S3 model bucket.

## Bootstrap (once per account)

Replace `REPLACE-UNIQUE-*` with globally unique bucket names.

```bash
cd infra/terraform/bootstrap
terraform init
terraform apply \
  -var="state_bucket_name=REPLACE-UNIQUE-fashion-mnist-tf-state" \
  -var="access_log_bucket_name=REPLACE-UNIQUE-fashion-mnist-tf-logs"
```

Then copy `backend.hcl.example` to `backend.hcl`, edit the bucket, and in `infra/terraform`:

```bash
terraform init -backend-config=backend.hcl
```

Use a different `key` per environment (`envs/dev/terraform.tfstate` vs `envs/prod/terraform.tfstate`).

## Enable AWS resources

In `data/dev.tfvars.json` (and prod): set `"cloud": "aws"` and `"region": "us-east-1"` (or your region). Keep domain placeholders until DNS is real. Helm/K8s remain drafts — Terraform does not deploy the UI join.

GitHub OIDC: `"manage_github_oidc": true` on the first environment only. Prod looks up the existing provider.

The `provision_plan` output lists backend (TFLite API), frontend (UI BFF), and the `/` vs `/api/` join (nginx publishes the UI only), plus platform resources (ECR ×2, S3 models, Secrets Manager, CloudWatch). Helm drafts that same join and, when `model.fetchFromS3` is true, an IRSA init container copies the gitignored `.tflite` from the models bucket. Put `API_TOKEN` into Secrets Manager; do not put the token in tfvars.
