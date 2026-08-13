# Infrastructure placeholder (Terraform)

No cloud resources are defined yet. Use this module later for cluster, registry, DNS, and TLS.

## Intended layout

```text
infra/terraform/
├── versions.tf      # terraform + provider constraints
├── variables.tf     # inputs (region, project, domain)
├── main.tf          # resources (none yet)
└── outputs.tf       # cluster endpoint, registry URL, etc.
```

## Next steps when a cloud target is chosen

1. Pick a provider (`hashicorp/aws`, `hashicorp/google`, or `hashicorp/azurerm`).
2. Add the provider block in `versions.tf`.
3. Define a Kubernetes cluster, container registry, and DNS records in `main.tf`.
4. Wire Helm / Argo CD in `infra/helm` and `infra/argocd` to the cluster output.

Do not apply this directory until providers and resources are filled in.
