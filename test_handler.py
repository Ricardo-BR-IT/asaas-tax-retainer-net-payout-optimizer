import pytest
from decimal import Decimal
from handler import execute_action, handle_webhook

def test_calculate_federal_tax_retention_invariants():
    payload = {
        "gross_amount": 5000.0,
        "retention_rates": {"iss": 0.05, "irrf": 0.015, "csll": 0.01, "pis_cofins": 0.0465}
    }
    result = execute_action("calculate_federal_tax_retention", payload, {})
    
    # Expected: 5000 * (0.05 + 0.015 + 0.01 + 0.0465) = 5000 * 0.1215 = 607.50
    assert result["total_retention"] == 607.50
    assert result["net_amount"] == 4392.50
    assert result["breakdown"]["iss"] == 250.00
    assert result["breakdown"]["irrf"] == 75.00
    assert result["breakdown"]["csll"] == 50.00
    assert result["breakdown"]["pis_cofins"] == 232.50

def test_actions_edge_cases():
    # Test apply_dynamic_split_net_of_taxes
    payload_split = {
        "gross_amount": 1000.0,
        "mdr_rate": 0.025,
        "total_retention": 50.0,
        "include_asaas_fee_in_deduction": True
    }
    res_split = execute_action("apply_dynamic_split_net_of_taxes", payload_split, {})
    assert res_split["fee"] == 25.00
    assert res_split["net_payout"] == 925.00

    # Test generate_compliance_tax_report
    payload_report = {"tax_year": 2023, "entity": "FLAPP_STORE"}
    res_report = execute_action("generate_compliance_tax_report", payload_report, {})
    assert res_report["status"] == "COMPLIANT"
    assert res_report["report_id"].startswith("REP-")
    assert len(res_report["report_id"]) == 12

def test_handle_webhook_flow():
    payload = {"value": 1000.0, "payment_id": "pay_999"}
    # Test PAYMENT_RECEIVED
    res = handle_webhook("PAYMENT_RECEIVED", payload, {"tenant_id": "t_1"})
    assert res["handled"] is True
    assert res["event_type"] == "PAYMENT_RECEIVED"
    assert "total_retention" in res["data"]
    
    # Test PAYMENT_OVERDUE
    res_overdue = handle_webhook("PAYMENT_OVERDUE", payload, {})
    assert res_overdue["handled"] is True
    assert res_overdue["data"]["new_total"] == 1030.00
    assert res_overdue["data"]["fine_amount"] == 20.00

def test_resilience_and_boundaries():
    # Test zero values
    payload_zero = {"gross_amount": 0.0, "retention_rates": {"tax": 0.1}}
    res_zero = execute_action("calculate_federal_tax_retention", payload_zero, {})
    assert res_zero["total_retention"] == 0.0
    
    # Test invalid action
    with pytest.raises(ValueError, match="Unknown action: INVALID"):
        execute_action("INVALID", {}, {})
        
    # Test malformed payload handling (should default to 0.00)
    payload_bad = {"gross_amount": "invalid_string"}
    res_bad = execute_action("calculate_federal_tax_retention", payload_bad, {})
    assert res_bad["total_retention"] == 0.0
    assert res_bad["net_amount"] == 0.0

    # Test webhook with missing data
    res_missing = handle_webhook("PAYMENT_RECEIVED", {}, {})
    assert res_missing["handled"] is True
    assert res_missing["data"]["total_retention"] == 0.00

def test_webhook_unhandled_event():
    res = handle_webhook("UNKNOWN_EVENT", {}, {})
    assert res["handled"] is False
    assert res["data"] == {}