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
