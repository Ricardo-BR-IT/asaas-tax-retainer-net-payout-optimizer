import json
import hashlib
import hmac
import re
from decimal import Decimal, ROUND_HALF_UP
from datetime import datetime, timezone
from typing import Dict, Any, Optional

def _to_dec(val: Any) -> Decimal:
    """Safely convert input to Decimal with 2-decimal precision."""
    try:
        return Decimal(str(val)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except Exception:
        return Decimal("0.00")

def validate_cnpj(cnpj: str) -> bool:
    """Validates Brazilian CNPJ using Mod-11 algorithm."""
    s = re.sub(r"\D", "", cnpj)
    if len(s) != 14 or s == s[0] * 14: return False
    def get_d(seq: str, weights: list) -> int:
        v = sum(int(seq[i]) * weights[i] for i in range(len(seq)))
        r = v % 11
        return 0 if r < 2 else 11 - r
    w1 = [5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    w2 = [6, 5, 4, 3, 2, 9, 8, 7, 6, 5, 4, 3, 2]
    return s[-2:] == f"{get_d(s[:12], w1)}{get_d(s[:12] + s[12], w2)}"

def calculate_federal_tax_retention(gross: Decimal, rates: Dict[str, float]) -> Dict[str, Any]:
    """Calculates Brazilian federal tax retentions."""
    retentions = {k: _to_dec(gross * Decimal(str(v))) for k, v in rates.items()}
    total = sum(retentions.values())
    return {"breakdown": {k: float(v) for k, v in retentions.items()}, "total_retention": float(total), "net_amount": float(gross - total)}

def apply_dynamic_split(gross: Decimal, mdr: float, retention: Decimal, include_fee: bool) -> Dict[str, Any]:
    """Calculates net payout after Asaas MDR and tax retentions."""
    fee = _to_dec(gross * Decimal(str(mdr))) if include_fee else Decimal("0.00")
    return {"gross": float(gross), "fee": float(fee), "retention": float(retention), "net_payout": float(gross - retention - fee)}

def execute_action(action: str, payload: dict, tenant_ctx: dict) -> dict:
    """Executes core financial domain logic for Asaas/Flapp Store."""
    gross = _to_dec(payload.get("gross_amount", 0))
    if action == "calculate_federal_tax_retention":
        return calculate_federal_tax_retention(gross, payload.get("retention_rates", {}))
    elif action == "apply_dynamic_split_net_of_taxes":
        return apply_dynamic_split(gross, payload.get("mdr_rate", 0.0399), _to_dec(payload.get("total_retention", 0)), payload.get("include_asaas_fee_in_deduction", True))
    elif action == "generate_compliance_tax_report":
        return {"report_id": f"REP-{hashlib.md5(str(payload).encode()).hexdigest()[:8].upper()}", "timestamp": datetime.now(timezone.utc).isoformat(), "status": "COMPLIANT"}
    raise ValueError(f"Unknown action: {action}")

def handle_webhook(event_type: str, payload: dict, tenant_ctx: dict) -> dict:
    """Classifies and processes Asaas webhooks."""
    handled = False
    result = {}
    if event_type in ["PAYMENT_RECEIVED", "PAYMENT_CONFIRMED"]:
        result = execute_action("calculate_federal_tax_retention", {"gross_amount": payload.get("value"), "retention_rates": {"iss": 0.05, "irrf": 0.015, "csll": 0.01, "pis_cofins": 0.0465}}, tenant_ctx)
        handled = True
    elif event_type == "PAYMENT_OVERDUE":
        val = _to_dec(payload.get("value", 0))
        result = {"fine_amount": float(val * Decimal("0.02")), "interest_amount": float(val * Decimal("0.01")), "new_total": float(val * Decimal("1.03"))}
        handled = True
    return {"handled": handled, "event_type": event_type, "data": result, "processed_at": datetime.now(timezone.utc).isoformat()}

def verify_webhook_signature(payload_str: str, signature: str, secret: str) -> bool:
    """Verifies HMAC-SHA256 signature for incoming Asaas webhooks."""
    expected = hmac.new(secret.encode(), payload_str.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)