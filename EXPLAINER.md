# EXPLAINER

## 1. The Ledger

**Balance Query:**
```sql
SELECT SUM(CASE WHEN entry_type='credit' THEN amount_paise ELSE 0 END) -
       SUM(CASE WHEN entry_type='debit' THEN amount_paise ELSE 0 END)
FROM ledger_ledgerentry
WHERE merchant_id = <merchant_id>
```
Credits and debits are modeled as immutable entries for auditability and atomicity.

## 2. The Lock

**Code:**
```python
with transaction.atomic():
    IdempotencyKey.objects.select_for_update().filter(...)
    Payout.objects.select_for_update().filter(...)
```
This uses PostgreSQL row-level locks to prevent race conditions.

## 3. The Idempotency

IdempotencyKey table stores keys per merchant. If a key exists, the same response is returned. If two requests race, only one creates the payout.

## 4. The State Machine

Illegal transitions are blocked by only allowing state changes in the Celery task, never backwards.

## 5. The AI Audit

AI suggested using Python arithmetic for balance checks. I replaced it with DB aggregation and row-level locking to avoid race conditions.