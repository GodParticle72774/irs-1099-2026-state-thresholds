"""Deterministic 2026 US 1099-NEC / 1099-K & IRS IRIS compliance validator.

Informational software utility only (Circular 230 disclaimer: not tax or legal advice).
"""
from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
import sys
from typing import Any


def load_rules(rules_path: Path) -> dict[str, Any]:
    """Load and structurally validate a 2026 statutory tax rules JSON file."""
    data = json.loads(rules_path.read_text(encoding="utf-8"))
    for req in ("schema_version", "tax_year", "federal_baseline", "jurisdictions"):
        if req not in data:
            raise ValueError(f"Missing required top-level key in ruleset: {req}")
    if int(data["tax_year"]) != 2026:
        raise ValueError(f"Expected tax_year 2026, got {data['tax_year']}")
    return data


def evaluate_payee(
    *,
    payee_id: str,
    state: str,
    nec_amount: float,
    k_amount: float = 0.0,
    k_txns: int = 0,
    state_tax_withheld: float = 0.0,
    rules: dict[str, Any],
) -> dict[str, Any]:
    """Evaluate federal and state 2026 1099-NEC/1099-K filing obligations for one payee."""
    code = state.strip().upper()
    fed = rules["federal_baseline"]
    jurisdictions = rules["jurisdictions"]

    fed_nec_req = nec_amount >= float(fed["1099_nec_threshold"])
    fed_k_req = (
        k_amount >= float(fed["1099_k_threshold_amount"])
        and k_txns >= int(fed["1099_k_threshold_txns"])
    )

    if code not in jurisdictions:
        return {
            "payee_id": payee_id,
            "state": code,
            "coverage": "not_in_ruleset",
            "federal_1099_nec_required": fed_nec_req,
            "federal_1099_k_required": fed_k_req,
            "state_1099_nec_required": None,
            "state_1099_k_required": None,
            "direct_state_portal_required": None,
            "cfsf_sub_2000_dead_zone_triggered": False,
            "warnings": [
                f"Jurisdiction '{code}' is not included in this ruleset sample. "
                "Load the full 51-jurisdiction tax_rules_2026.json to evaluate all US states + DC."
            ],
        }

    rule = jurisdictions[code]
    nec_thresh = rule.get("nec_threshold")
    k_amt_thresh = rule.get("k_threshold_amount")
    k_txn_thresh = int(rule.get("k_threshold_txns") or 0)

    state_nec_req = False
    if state_tax_withheld > 0 and rule.get("withholding_forces_direct", False):
        state_nec_req = True
    elif nec_thresh is not None and nec_amount >= float(nec_thresh):
        if rule.get("requires_federal_filing", False):
            state_nec_req = fed_nec_req
        else:
            state_nec_req = True

    state_k_req = False
    if k_amt_thresh is not None and k_amount >= float(k_amt_thresh):
        if k_txn_thresh <= 0 or k_txns >= k_txn_thresh:
            state_k_req = True

    dead_zone = bool(
        state_nec_req
        and not fed_nec_req
        and rule.get("cfsf_sub_2000_dead_zone", False)
    )
    direct_portal = bool(
        state_nec_req
        and (
            rule.get("direct_portal_required", False)
            or dead_zone
            or (state_tax_withheld > 0 and rule.get("withholding_forces_direct", False))
        )
    )

    warnings: list[str] = []
    if dead_zone:
        warnings.append(
            f"SUB-$2000 CF/SF DEAD-ZONE: {code} requires 1099-NEC at ${nec_thresh}, "
            f"below the federal $2,000 OBBBA threshold; IRS CF/SF will NOT forward this return. "
            f"File directly via {rule.get('portal_name')} ({rule.get('export_format')})."
        )
    elif direct_portal:
        warnings.append(
            f"DIRECT STATE PORTAL REQUIRED: {code} requires direct upload to "
            f"{rule.get('portal_name')} ({rule.get('export_format')}) by {rule.get('due_date')}."
        )
    if rule.get("advisory"):
        warnings.append(str(rule["advisory"]))

    return {
        "payee_id": payee_id,
        "state": code,
        "state_name": rule.get("name", code),
        "tier": rule.get("tier"),
        "coverage": "covered",
        "federal_1099_nec_required": fed_nec_req,
        "federal_1099_k_required": fed_k_req,
        "state_1099_nec_required": state_nec_req,
        "state_1099_k_required": state_k_req,
        "direct_state_portal_required": direct_portal,
        "cfsf_sub_2000_dead_zone_triggered": dead_zone,
        "portal_name": rule.get("portal_name"),
        "export_format": rule.get("export_format"),
        "due_date": rule.get("due_date"),
        "warnings": warnings,
    }


def evaluate_batch(payees: list[dict[str, Any]], rules: dict[str, Any]) -> dict[str, Any]:
    """Evaluate a full batch of payees and aggregate IRS IRIS e-file requirements."""
    results = [
        evaluate_payee(
            payee_id=str(p["payee_id"]),
            state=str(p["state"]),
            nec_amount=float(p.get("nec_amount", 0.0) or 0.0),
            k_amount=float(p.get("k_amount", 0.0) or 0.0),
            k_txns=int(p.get("k_txns", 0) or 0),
            state_tax_withheld=float(p.get("state_tax_withheld", 0.0) or 0.0),
            rules=rules,
        )
        for p in payees
    ]
    fed = rules["federal_baseline"]
    total_fed_returns = sum(
        int(r["federal_1099_nec_required"]) + int(r["federal_1099_k_required"])
        for r in results
    )
    iris_mandatory = total_fed_returns >= int(fed["efile_aggregate_threshold"])
    dead_zone_count = sum(1 for r in results if r["cfsf_sub_2000_dead_zone_triggered"])
    direct_portal_count = sum(1 for r in results if r["direct_state_portal_required"])
    uncovered_states = sorted({r["state"] for r in results if r["coverage"] != "covered"})

    return {
        "schema_version": rules["schema_version"],
        "tax_year": rules["tax_year"],
        "verified_date": rules.get("verified_date"),
        "disclaimer": "Informational compliance utility only; not tax or legal advice (Circular 230).",
        "summary": {
            "payees_evaluated": len(results),
            "federal_returns_required": total_fed_returns,
            "irs_iris_mandatory_efile": iris_mandatory,
            "irs_fire_retired": bool(fed.get("fire_retired", True)),
            "federal_efile_system": fed.get("efile_system", "IRS_IRIS"),
            "federal_due_date": fed.get("due_date", "2027-02-01"),
            "dead_zone_traps_found": dead_zone_count,
            "direct_state_portal_filings": direct_portal_count,
            "uncovered_jurisdictions": uncovered_states,
        },
        "results": results,
    }


def load_payees_csv(csv_path: Path) -> list[dict[str, Any]]:
    """Read payee rows from a UTF-8 CSV file."""
    with csv_path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Deterministic 2026 US 1099-NEC/1099-K & IRS IRIS compliance validator."
    )
    parser.add_argument("--input", required=True, type=Path, help="Path to payees CSV or JSON file.")
    parser.add_argument(
        "--rules",
        type=Path,
        default=Path(__file__).resolve().parent / "rules_sample_5_states.json",
        help="Path to 2026 rules JSON (defaults to 5-state MIT sample).",
    )
    parser.add_argument(
        "--fail-on-dead-zone",
        action="store_true",
        help="Exit 2 if any sub-$2,000 CF/SF dead-zone trap is detected (for CI gates).",
    )
    args = parser.parse_args(argv)

    rules = load_rules(args.rules)
    if args.input.suffix.lower() == ".json":
        payees = json.loads(args.input.read_text(encoding="utf-8"))
    else:
        payees = load_payees_csv(args.input)

    report = evaluate_batch(payees, rules)
    print(json.dumps(report, indent=2))
    if args.fail_on_dead_zone and report["summary"]["dead_zone_traps_found"] > 0:
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
