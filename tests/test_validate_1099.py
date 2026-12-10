"""Unit tests for the 2026 US 1099-NEC / 1099-K & IRS IRIS validator."""
from __future__ import annotations

import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import validate_1099 as v


def test_sample_5_states_dead_zone_and_mo_statute() -> None:
    rules = v.load_rules(ROOT / "rules_sample_5_states.json")
    assert len(rules["jurisdictions"]) == 5

    # MO RSMo 143.591: requires federal filing duty AND >= $1,200 MO-source income
    res_mo_sub = v.evaluate_payee(
        payee_id="P-MO-SUB",
        state="MO",
        nec_amount=1500.0,
        rules=rules,
    )
    assert res_mo_sub["federal_1099_nec_required"] is False
    assert res_mo_sub["state_1099_nec_required"] is False
    assert res_mo_sub["cfsf_sub_2000_dead_zone_triggered"] is False

    res_mo_fed = v.evaluate_payee(
        payee_id="P-MO-FED",
        state="MO",
        nec_amount=2400.0,
        rules=rules,
    )
    assert res_mo_fed["federal_1099_nec_required"] is True
    assert res_mo_fed["state_1099_nec_required"] is True
    assert res_mo_fed["direct_state_portal_required"] is True

    # OK: true sub-$2,000 CF/SF dead-zone ($750 threshold, no federal duty required)
    res_ok = v.evaluate_payee(
        payee_id="P-OK",
        state="OK",
        nec_amount=850.0,
        rules=rules,
    )
    assert res_ok["federal_1099_nec_required"] is False
    assert res_ok["state_1099_nec_required"] is True
    assert res_ok["cfsf_sub_2000_dead_zone_triggered"] is True
    assert res_ok["direct_state_portal_required"] is True


def test_mt_direct_iris_xml_and_ms_advisory() -> None:
    rules = v.load_rules(ROOT / "rules_sample_5_states.json")
    res_mt = v.evaluate_payee(payee_id="P-MT", state="MT", nec_amount=700.0, rules=rules)
    assert res_mt["state_1099_nec_required"] is True
    assert res_mt["direct_state_portal_required"] is True
    assert res_mt["export_format"] == "IRIS_XML"

    res_ms = v.evaluate_payee(payee_id="P-MS", state="MS", nec_amount=2200.0, rules=rules)
    assert res_ms["federal_1099_nec_required"] is True
    assert any("Mississippi TAP" in w for w in res_ms["warnings"])


def test_iris_10_return_mandatory_efile_trigger() -> None:
    rules = v.load_rules(ROOT / "rules_sample_5_states.json")
    payees = [{"payee_id": f"P-{i}", "state": "MO", "nec_amount": 2500.0} for i in range(10)]
    report = v.evaluate_batch(payees, rules)
    assert report["summary"]["federal_returns_required"] == 10
    assert report["summary"]["irs_iris_mandatory_efile"] is True
    assert report["summary"]["irs_fire_retired"] is True


def test_uncovered_state_prompts_full_pack() -> None:
    rules = v.load_rules(ROOT / "rules_sample_5_states.json")
    res_ca = v.evaluate_payee(payee_id="P-CA", state="CA", nec_amount=800.0, rules=rules)
    assert res_ca["coverage"] == "not_in_ruleset"
    assert res_ca["warnings"]


def test_cli_fail_on_dead_zone_exit_code(capsys) -> None:
    rc = v.main(
        [
            "--input",
            str(ROOT / "sample_payees.csv"),
            "--rules",
            str(ROOT / "rules_sample_5_states.json"),
            "--fail-on-dead-zone",
        ]
    )
    captured = capsys.readouterr()
    parsed = json.loads(captured.out)
    assert rc == 2
    assert parsed["summary"]["dead_zone_traps_found"] == 4
