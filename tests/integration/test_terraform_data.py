"""Integration: Terraform env data stays separate from stack code."""

from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TF = ROOT / "infra" / "terraform"


def _tfvars(name: str) -> dict:
    return json.loads((TF / "data" / name).read_text(encoding="utf-8"))


def _variable_names() -> set[str]:
    text = (TF / "variables.tf").read_text(encoding="utf-8")
    return set(re.findall(r'variable\s+"([^"]+)"', text))


def test_tfvars_live_under_data_not_next_to_code():
    assert (TF / "data" / "dev.tfvars.json").is_file()
    assert (TF / "data" / "prod.tfvars.json").is_file()
    assert not (TF / "dev.tfvars.json").exists()
    assert not (TF / "prod.tfvars.json").exists()
    assert (TF / "main.tf").is_file()
    assert (TF / "variables.tf").is_file()
    assert (TF / "provider.tf").is_file()
    assert (TF / "output.tf").is_file()


def test_tfvars_keys_match_variable_contract():
    names = _variable_names()
    for env_file in ("dev.tfvars.json", "prod.tfvars.json"):
        data = _tfvars(env_file)
        assert set(data) == names


def test_dev_and_prod_are_separated_environments():
    dev = _tfvars("dev.tfvars.json")
    prod = _tfvars("prod.tfvars.json")
    assert dev["environment"] == "dev"
    assert prod["environment"] == "prod"
    assert dev["cloud"] == ""
    assert prod["cloud"] == ""
    assert prod["min_replicas"] >= dev["min_replicas"]
    assert prod["max_replicas"] >= dev["max_replicas"]
    assert prod["replica_count"] > dev["replica_count"]
    assert dev["domain"] != prod["domain"]
    assert 1 <= prod["target_cpu_utilization"] <= 100
    assert dev["memory_request"] == "2Gi"
    assert prod["memory_request"] == "2Gi"
    assert dev["memory_limit"] == "4Gi"
    assert "frontend" in dev["frontend_image_repository"]
    assert prod["single_nat_gateway"] is False
    assert dev["manage_github_oidc"] is True
    assert prod["manage_github_oidc"] is False
    assert dev["frontend_replica_count"] == 2
    assert "models" in dev["model_bucket_name"]


def test_aws_modules_and_bootstrap_exist():
    modules = ("network", "kms", "ecr", "eks", "iam_github_oidc")
    for name in modules:
        assert (TF / "modules" / name / "main.tf").is_file()
    assert (TF / "bootstrap" / "main.tf").is_file()
    assert (TF / "backend.hcl.example").is_file()
    main = (TF / "main.tf").read_text(encoding="utf-8")
    outputs = (TF / "output.tf").read_text(encoding="utf-8")
    assert 'var.cloud == "aws"' in main
    assert "module \"ecr_frontend\"" in main
    assert "aws_secretsmanager_secret" in main
    assert "aws_s3_bucket" in main
    assert "aws_cloudwatch_log_group" in main
    assert "local.workload.backend" in outputs
    assert "local.workload.frontend" in outputs
    assert "local.workload.join" in outputs
    assert "ready_path" in (TF / "main.tf").read_text(encoding="utf-8")
    assert "provision_plan" in outputs
    assert "ecr_frontend" in outputs
    assert "s3_tflite_models" in outputs
    assert "cloudwatch_frontend" in outputs


def test_aws_encryption_and_tls_only_s3_are_declared():
    main = (TF / "main.tf").read_text(encoding="utf-8")
    kms = (TF / "modules" / "kms" / "main.tf").read_text(encoding="utf-8")
    ecr = (TF / "modules" / "ecr" / "main.tf").read_text(encoding="utf-8")
    eks = (TF / "modules" / "eks" / "main.tf").read_text(encoding="utf-8")
    assert "enable_key_rotation     = true" in kms
    assert "scan_on_push = true" in ecr
    assert "encryption_type = \"KMS\"" in ecr
    assert "encryption_config" in eks
    assert 'resources = ["secrets"]' in eks
    assert "block_public_acls" in main
    assert "aws:kms" in main
    assert "aws_s3_bucket_policy" in main
    assert "aws:SecureTransport" in main
    assert "aws_vpc_endpoint" in main
    assert "com.amazonaws." in main
    assert "kms_key_id" in main
    assert "aws_kms_key_policy" in main
    network = (TF / "modules" / "network" / "main.tf").read_text(encoding="utf-8")
    assert "aws_flow_log" in network
    assert "private_route_table_ids" in (TF / "modules" / "network" / "outputs.tf").read_text(
        encoding="utf-8"
    )


