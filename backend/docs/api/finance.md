# Finance API

Base prefix:

```text
/api/v1/finance/
```

The finance module is a simplified governance-safe financial tracking system. It is not a full ERP or double-entry accounting engine.

## Endpoint Summary

| Method | Endpoint | Purpose |
| --- | --- | --- |
| `GET/POST` | `/api/v1/finance/categories/` | Finance categories |
| `GET/POST` | `/api/v1/finance/banks/` | Bank accounts |
| `GET` | `/api/v1/finance/banks/{id}/balance/` | Balance summary |
| `GET/POST` | `/api/v1/finance/income/` | Income transactions |
| `POST` | `/api/v1/finance/income/{id}/verify/` | Verify income |
| `POST` | `/api/v1/finance/income/{id}/finalize/` | Finalize income and update balance |
| `GET/POST` | `/api/v1/finance/expenses/` | Expense transactions |
| `POST` | `/api/v1/finance/expenses/{id}/submit-approval/` | Submit expense approval |
| `POST` | `/api/v1/finance/expenses/{id}/generate-receipt/` | Generate expense receipt |
| `GET/POST` | `/api/v1/finance/adjustments/` | Interest/correction adjustments |
| `GET` | `/api/v1/finance/receipts/` | Receipt list |
| `GET` | `/api/v1/finance/receipts/{id}/download/` | Receipt file/metadata |
| `GET` | `/api/v1/finance/snapshots/` | Monthly snapshots |
| `POST` | `/api/v1/finance/snapshots/generate-monthly/` | Generate snapshot |
| `GET` | `/api/v1/finance/movements/` | Balance movements |
| `GET` | `/api/v1/finance/audit/` | Finance audit logs |
| `GET/POST` | `/api/v1/finance/attachments/` | Financial attachments |
| `GET` | `/api/v1/finance/attachments/{id}/download/` | Secure attachment download |
| `GET` | `/api/v1/finance/workflow/pending-approvals/` | Pending finance approvals |
| `POST` | `/api/v1/finance/workflow/vote/` | Finance approval vote |
| `GET` | `/api/v1/finance/workflow/finalized-records/` | Finalized records |
| `GET` | `/api/v1/finance/workflow/balance-summary/` | Balance summary |
| `GET` | `/api/v1/finance/summary/monthly/` | Monthly summary |
| `POST` | `/api/v1/finance/closing/monthly/` | Official monthly close |
| `GET` | `/api/v1/finance/reconciliation/` | Reconciliation report |
| `GET` | `/api/v1/finance/exports/csv/` | Finance CSV export |

All finance endpoints require finance-governance authorization unless explicitly configured otherwise.

## Income Flow

Create:

```http
POST /api/v1/finance/income/
Authorization: Bearer <finance-access>
Content-Type: application/json
```

```json
{
  "payer_name": "Amina Bekele",
  "related_member": "member-uuid",
  "amount": "100.00",
  "category": "income-category-uuid",
  "bank_account": "bank-account-uuid",
  "payment_date": "2026-05-23",
  "payment_method": "manual_bank_transfer",
  "reference_number": "BANK-REF-001"
}
```

Verify:

```http
POST /api/v1/finance/income/{id}/verify/
```

Finalize:

```http
POST /api/v1/finance/income/{id}/finalize/
```

Finalization:

- marks income finalized
- increases bank balance
- generates immutable receipt

## Expense Flow

Create draft:

```http
POST /api/v1/finance/expenses/
Authorization: Bearer <finance-access>
Content-Type: application/json
```

```json
{
  "receiver_name": "Supplier Ltd",
  "amount": "250.00",
  "category": "expense-category-uuid",
  "bank_from": "bank-account-uuid",
  "receiver_bank_details": "Masked bank details",
  "reason": "Training materials"
}
```

Submit for approval:

```http
POST /api/v1/finance/expenses/{id}/submit-approval/
```

Balances do not change when an expense is created or submitted. Balance changes only after approval and finalization.

## Finance Voting

```http
POST /api/v1/finance/workflow/vote/
Authorization: Bearer <finance-governance-access>
Content-Type: application/json
```

```json
{
  "approval_request": "approval-request-uuid",
  "decision": "approve",
  "comments": "Within approved budget."
}
```

Rejected expenses never affect balance and do not generate receipts.

## Monthly Closing

```http
POST /api/v1/finance/closing/monthly/
Authorization: Bearer <finance-access>
Content-Type: application/json
```

```json
{
  "bank_account": "bank-account-uuid",
  "year": 2026,
  "month": 5
}
```

Monthly snapshots are immutable.

## CSV Export

```http
GET /api/v1/finance/exports/csv/?export_type=income&start_date=2026-05-01&end_date=2026-05-31
Authorization: Bearer <finance-access>
```

Supported `export_type` values:

- `income`
- `expenses`
- `monthly_summary`
- `reconciliation`
- `membership_payments`

## Immutable Finance Rules

Finalized finance records cannot be edited or deleted. Frontends should disable edit/delete controls for finalized records and still handle backend validation errors.
