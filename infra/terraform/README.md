# Terraform

Cloud-agnostic stack. **Code** (how resources are declared) stays in `.tf` files. **Environment data** (what each env wants) lives in `data/` and is never mixed into the code tree.

```text
infra/terraform/
├── data/
│   ├── dev.tfvars.json    # env values only
│   └── prod.tfvars.json
├── main.tf                # resource wiring (none yet)
├── variables.tf           # input contract
├── provider.tf            # cloud provider slot (unset)
├── output.tf              # stack outputs
└── versions.tf            # terraform version constraint
```

`cloud` and `region` are empty until a platform is chosen (`aws`, `gcp`, or `azure`). Switching clouds should not require duplicating env files — only filling those fields and implementing `modules/<cloud>`.

## Plan an environment

From `infra/terraform`:

```bash
terraform init
terraform plan -var-file=data/dev.tfvars.json
terraform plan -var-file=data/prod.tfvars.json
```

Do not `apply` until a provider is configured in `provider.tf` and resources exist in `main.tf`.
