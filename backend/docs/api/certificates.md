# Certificates API

Base prefix:

```text
/api/v1/certificates/
```

Certificates are authoritative QR-verifiable records.

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `GET` | `/api/v1/certificates/` | Committee | List visible certificates |
| `POST` | `/api/v1/certificates/` | Committee | Issue certificate |
| `GET` | `/api/v1/certificates/{id}/` | Owner/committee | Certificate detail |
| `GET` | `/api/v1/certificates/my/` | Bearer | Current user's certificates |
| `POST` | `/api/v1/certificates/{id}/revoke/` | Committee | Revoke certificate |
| `GET` | `/api/v1/certificates/verify/{qr_token}/` | Public | Public QR verification |

## Issue Certificate

```http
POST /api/v1/certificates/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "user": "user-uuid",
  "certificate_title": "Environmental Membership Certificate",
  "issued_for": "Active association membership.",
  "expiry_date": "2027-05-23T00:00:00Z"
}
```

Response includes:

```json
{
  "certificate_code": "CERT-2026-0001",
  "full_name": "Amina Bekele",
  "certificate_title": "Environmental Membership Certificate",
  "issued_for": "Active association membership.",
  "issued_date": "2026-05-23T10:00:00Z",
  "expiry_date": "2027-05-23T00:00:00Z",
  "status": "active",
  "qr_image_url": "https://your-domain.example/media/..."
}
```

Immutable facts after issuance:

- full name snapshot
- issued purpose
- issued date

## My Certificates

```http
GET /api/v1/certificates/my/
Authorization: Bearer <access>
```

Use this for member certificate wallets.

## Revoke

```http
POST /api/v1/certificates/{id}/revoke/
Authorization: Bearer <committee-access>
Content-Type: application/json
```

```json
{
  "reason": "Issued in error."
}
```

Revoked certificates are not deleted. They remain publicly verifiable as revoked.

## Public Verification

```http
GET /api/v1/certificates/verify/{qr_token}/
```

Public response:

```json
{
  "certificate_code": "CERT-2026-0001",
  "full_name": "Amina Bekele",
  "certificate_title": "Environmental Membership Certificate",
  "issued_for": "Active association membership.",
  "issued_date": "2026-05-23T10:00:00Z",
  "expiry_date": "2027-05-23T00:00:00Z",
  "status": "active",
  "is_valid": true
}
```

Not found:

```json
{
  "verification_result": "not_found",
  "is_valid": false
}
```

## QR Payload

The QR code should lead to:

```text
https://your-domain.example/api/v1/certificates/verify/{qr_token}/
```

or encode:

```json
{
  "certificate_code": "CERT-2026-0001",
  "qr_token": "secure-random-token"
}
```

The URL format is preferred for direct public scanning.
