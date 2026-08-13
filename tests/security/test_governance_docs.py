"""Governance docs must stay mappings, not certification claims."""

from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GOV = ROOT / "docs" / "governance"

REQUIRED = [
    "appsec_scanning.md",
    "intended_use.md",
    "owasp_top_10.md",
    "zero_trust_mapping.md",
    "prompt_injection.md",
    "ai_rmf_profile.md",
    "fedramp_control_mapping.md",
    "control_traceability.md",
    "risk_register.md",
    "branch_protection.md",
    "remaining_work.md",
    "residual_risk_acceptance.md",
]


def test_governance_files_exist():
    missing = [name for name in REQUIRED if not (GOV / name).is_file()]
    assert missing == []


def test_docs_do_not_claim_certification_or_ato():
    blob = "\n".join((GOV / name).read_text(encoding="utf-8").lower() for name in REQUIRED)
    assert "not" in blob and "certification" in blob
    assert "not" in blob and "fedramp authorization" in blob
    assert "nist certification" in blob
    forbidden = (
        "nist certified",
        "fedramp authorized",
        "fedramp authorization to operate",
        "we are fedramp",
    )
    for phrase in forbidden:
        assert phrase not in blob


def test_supply_chain_files_exist_and_do_not_claim_ato():
    security = (ROOT / "SECURITY.md").read_text(encoding="utf-8").lower()
    owners = (ROOT / ".github" / "CODEOWNERS").read_text(encoding="utf-8")
    dependabot = (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
    assert "not" in security and "fedramp authorized" in security
    assert "nist certification" in security
    assert "@koenchill" in owners
    assert "package-ecosystem: pip" in dependabot
    assert "package-ecosystem: github-actions" in dependabot


def test_branch_protection_names_match_workflows():
    doc = (GOV / "branch_protection.md").read_text(encoding="utf-8")
    ci = (ROOT / ".github" / "workflows" / "ci-security.yml").read_text(encoding="utf-8")
    iac = (ROOT / ".github" / "workflows" / "iac.yml").read_text(encoding="utf-8")
    qa = (ROOT / ".github" / "workflows" / "qa.yml").read_text(encoding="utf-8")
    for name in ("sast", "sca", "dast", "join-smoke"):
        assert f"name: {name}" in ci
        assert name in doc
    assert "name: helm-lint" in iac
    assert "name: terraform-plan" in iac
    assert "name: pytest" in qa
    assert "helm-lint" in doc
    scorecard = (ROOT / "infra" / "github" / "workflows" / "scorecard.yml").read_text(
        encoding="utf-8"
    )
    assert "DRAFT" in scorecard
    assert "workflow_dispatch" in scorecard


def test_readme_describes_bff_tflite_and_iac():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    for token in ("tflite-runtime", "iac.yml", "/ready", "BFF"):
        assert token in readme, f"README missing {token}"
    assert "rewrites `/api`" not in readme
    assert "`/` and `/api/` → frontend" in readme
