# Authentication API

Authentication uses email/password login plus JWT access and refresh tokens.

Base prefix:

```text
/api/v1/auth/
```

## Endpoint Summary

| Method | Endpoint | Auth | Purpose |
| --- | --- | --- | --- |
| `POST` | `/api/v1/auth/register/` | Public | Create a new account |
| `POST` | `/api/v1/auth/login/` | Public | Login and receive JWT tokens |
| `POST` | `/api/v1/auth/logout/` | Bearer | Blacklist refresh token |
| `GET` | `/api/v1/auth/profile/` | Bearer | Read current user's profile |
| `PUT` | `/api/v1/auth/profile/` | Bearer | Update profile |
| `POST` | `/api/v1/auth/token/` | Public | SimpleJWT token obtain pair |
| `POST` | `/api/v1/auth/token/refresh/` | Public | Refresh access token |
| `POST` | `/api/v1/auth/token/verify/` | Public | Verify token validity |
| `POST` | `/api/v1/auth/password-reset/` | Public | Request reset token package |
| `POST` | `/api/v1/auth/password-reset/confirm/` | Public | Confirm password reset |
| `POST` | `/api/v1/auth/email-verification/send/` | Bearer | Request verification token |
| `POST` | `/api/v1/auth/email-verification/confirm/` | Public | Confirm email verification |

## Register

```http
POST /api/v1/auth/register/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!",
  "password_confirm": "StrongPassword123!"
}
```

Typical response:

```json
{
  "user": {
    "id": "6d2d7ac7-1f9e-45c6-8462-032a42c594c2",
    "email": "user@example.com",
    "is_committee_member": false,
    "is_committee_active": false,
    "committee_position": null,
    "committee_profile": null,
    "is_member": false,
    "is_active_member": false,
    "member_id": null,
    "membership_status": null,
    "member": null
  },
  "email_verification_required": true
}
```

Registration does not automatically create a member record. The user must submit a membership application through the members API.

## Login

```http
POST /api/v1/auth/login/
Content-Type: application/json
```

```json
{
  "email": "user@example.com",
  "password": "StrongPassword123!"
}
```

Response:

```json
{
  "access": "eyJ...",
  "refresh": "eyJ...",
  "user": {
    "id": "6d2d7ac7-1f9e-45c6-8462-032a42c594c2",
    "email": "user@example.com",
    "email_verified": true,
    "is_committee_member": true,
    "is_committee_active": true,
    "committee_position": "finance",
    "committee_position_label": "Finance",
    "committee_profile": {
      "id": "1d3ad7aa-58b8-4b0b-8186-5286f39e35fb",
      "position": "finance",
      "position_label": "Finance",
      "is_active": true,
      "appointed_at": "2026-06-01T09:00:00Z"
    },
    "is_member": true,
    "is_active_member": true,
    "member_id": "3638c4bd-33cb-4528-b9f9-18fe83c82d60",
    "member_number": "MEM-2026-0001",
    "membership_status": "active",
    "membership_type": "regular",
    "membership_type_label": "Regular",
    "member": {
      "id": "3638c4bd-33cb-4528-b9f9-18fe83c82d60",
      "member_number": "MEM-2026-0001",
      "status": "active",
      "is_active": true,
      "membership_type": "regular",
      "membership_type_label": "Regular",
      "join_date": "2026-06-01",
      "expiry_date": "2027-06-01"
    }
  }
}
```

`GET /api/v1/auth/profile/` returns the same membership and committee identity
fields. Registered users without a member record return `is_member: false`;
members return their member id, membership status, and membership type.
`is_active_member` identifies active memberships. Committee users return their
committee profile and position.

Use the access token on protected endpoints:

```http
Authorization: Bearer eyJ...
```

## Refresh

```http
POST /api/v1/auth/token/refresh/
Content-Type: application/json
```

```json
{
  "refresh": "eyJ..."
}
```

Response may include a rotated refresh token depending on SimpleJWT settings:

```json
{
  "access": "new-access-token",
  "refresh": "new-refresh-token"
}
```

Frontend clients must update stored tokens if a new refresh token is returned.

## Logout

```http
POST /api/v1/auth/logout/
Authorization: Bearer <access>
Content-Type: application/json
```

```json
{
  "refresh": "eyJ..."
}
```

Response:

```json
{
  "detail": "Logged out successfully."
}
```

Logout invalidates the refresh token and rotates the user's security stamp. Frontends must remove all local token state after a successful logout. If logout fails because the token is already invalid, still clear the frontend session.

## Password Reset

Request:

```http
POST /api/v1/auth/password-reset/
```

```json
{
  "email": "user@example.com"
}
```

Confirm:

```http
POST /api/v1/auth/password-reset/confirm/
```

```json
{
  "uid": "encoded-user-id",
  "token": "reset-token",
  "new_password": "NewStrongPassword123!",
  "new_password_confirm": "NewStrongPassword123!"
}
```

In development/test modes the backend may return token delivery metadata directly. Production deployments should deliver reset links by email.

## Email Verification

Send verification token:

```http
POST /api/v1/auth/email-verification/send/
Authorization: Bearer <access>
```

Confirm:

```http
POST /api/v1/auth/email-verification/confirm/
Content-Type: application/json
```

```json
{
  "uid": "encoded-user-id",
  "token": "verification-token"
}
```

## Frontend Token Storage Guidance

Preferred web strategy:

- Store access token in memory.
- Store refresh token in memory when possible.
- Refresh after page reload by requiring login again, or by future httpOnly cookie support.

Acceptable but higher-risk strategy:

- Store refresh token in secure storage/localStorage only when business requirements require persistent login.
- Protect against XSS aggressively.
- Clear storage on logout and refresh failure.

Avoid:

- Putting JWTs in URLs.
- Logging JWTs.
- Storing access tokens in Redux/devtools-visible long-lived state.

Mobile strategy:

- Store refresh tokens in platform secure storage: iOS Keychain or Android Keystore-backed storage.
- Keep access tokens in memory.
- Refresh on app foreground if close to expiration.

## Auth Failure Handling

| Status | Meaning | Frontend action |
| --- | --- | --- |
| `401` | Missing/expired/invalid token | Try one refresh, then logout |
| `403` | Authenticated but not allowed | Show permission/role message |
| `429` | Throttled login/reset | Show cooldown and disable retry briefly |

Do not repeatedly refresh on every failed request. Use a single-flight refresh queue so multiple concurrent `401` responses do not trigger many refresh calls.
