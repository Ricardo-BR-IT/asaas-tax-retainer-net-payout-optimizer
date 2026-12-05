# Asaas Tax-Retainer & Net-Payout Optimizer (ASAAS)

Automates the complex calculation of federal tax retentions (ISS, IRRF, CSLL, PIS, COFINS) on every Asaas payment receipt and dynamically adjusts the net payout to sub-accounts, ensuring legal compliance with Brazilian tax law while preventing cash flow leakage.

- **Live Cloud Console & OAuth Install:** https://www.cronorio.com.br/platform-hub/apps/asaas/asaas-tax-retainer-net-payout-optimizer
- **REST Execution Endpoint:** `https://www.cronorio.com.br/platform-hub/api/asaas/asaas-tax-retainer-net-payout-optimizer/execute`
- **Webhook Receiver:** `https://www.cronorio.com.br/platform-hub/webhooks/asaas/asaas-tax-retainer-net-payout-optimizer`
- **Commercial License (Stripe / PIX):** https://www.cronorio.com.br/venture-studio/apps/asaas-tax-retainer-net-payout-optimizer/checkout.php?plan=Pro&amount=79

## Run Tests Locally
```bash
pytest test_handler.py -v
```
