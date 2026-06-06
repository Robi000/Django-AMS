# Accounts and Profile API

Accounts are email-based identities. Authentication endpoints are documented in [authentication.md](authentication.md); this file focuses on profile and account consumption.

## Current User Profile

```http
GET /api/v1/auth/profile/
Authorization: Bearer <access>
```

Use this after login or app reload to hydrate the current user/profile state.

```json
{
  "id": "profile-uuid",
  "first_name": "Amina",
  "last_name": "Bekele",
  "phone_number": "+251...",
  "address": "Addis Ababa",
  "professional_title": "Environmental Specialist",
  "bio": "..."
}
```

Update profile:

```http
PUT /api/v1/auth/profile/
Authorization: Bearer <access>
Content-Type: application/json
```

```json
{
  "first_name": "Amina",
  "last_name": "Bekele",
  "professional_title": "Environmental Specialist"
}
```

## User Summary Shape

Many responses include a nested user summary:

```json
{
  "id": "user-uuid",
  "email": "user@example.com",
  "full_name": "Amina Bekele",
  "is_committee_member": false,
  "committee_position": null
}
```

Committee users may expose:

```json
{
  "is_committee_member": true,
  "committee_position": "secretary"
}
```

## Frontend Guidance

- Treat email as the login identifier.
- Treat profile fields as optional; fall back to email when no full name exists.
- Re-fetch profile after profile update, login, refresh failure, or role-sensitive `403`.
- Do not infer membership status from account existence. Use the members API.



1. POST /register/
2. POST /login/
3. GET /profile/
4. PUT /profile/
5. POST /token/verify/
6. POST /token/refresh/
7. POST /email-verification/send/
8. POST /email-verification/confirm/
9. POST /password-reset/request/
10. POST /password-reset/confirm/
11. POST /logout/
12. POST /token/refresh/   ← should fail after logout