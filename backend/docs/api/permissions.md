# Permissions and Governance Rules

The backend enforces permissions. Frontend role checks are for user experience only.

## User Classes

| Class | Meaning |
| --- | --- |
| Public | No authenticated user |
| User | Authenticated account |
| Member | Authenticated user with member record |
| Committee | Active committee profile |
| Finance governance | President, Finance, or Accountant committee position |
| Super admin | Django superuser / emergency governance user |

## Committee Positions

- President
- Deputy President
- Secretary
- Finance
- Accountant

## Permission Matrix

| Feature | Public | Member | Committee | Finance | President |
| --- | --- | --- | --- | --- | --- |
| Login/register | Yes | Yes | Yes | Yes | Yes |
| View own profile | No | Yes | Yes | Yes | Yes |
| Submit membership application | No | Yes | Yes | Yes | Yes |
| View all members | No | Own only | Yes | Yes | Yes |
| Vote on approvals | No | No | Yes, if eligible | Yes, if eligible | Yes |
| Create publication draft | No | Yes | Yes | Yes | Yes |
| Publish publication directly | No | No | No | No | No |
| Publication approval | No | No | Yes | Yes | Yes |
| View published/public jobs | Yes | Yes | Yes | Yes | Yes |
| Create/edit jobs | No | No | Yes | Yes | Yes |
| Issue/revoke certificates | No | No | Yes | Yes | Yes |
| Verify certificate QR | Yes | Yes | Yes | Yes | Yes |
| Create documents | No | No | Yes | Yes | Yes |
| Download protected documents | Only public | Rule-based | Yes | Yes | Yes |
| Create income records | No | No | Restricted | Yes | Yes |
| Submit expenses | No | No | Restricted | Yes | Yes |
| Finalize approved finance actions | No | No | Restricted | Yes | Yes |
| Finance reports/exports | No | No | No, except allowed roles | Yes | Yes |
| Executive dashboard | No | No | Yes | Yes | Yes |

## UI Guidance

Hide actions the user cannot normally perform, but still handle backend denial:

- `401`: login or refresh token
- `403`: show permission message
- `404`: record may not exist or may be hidden by object permissions

## Ownership Rules

Members can normally view or modify only their own:

- applications
- member profile
- member documents
- renewals
- certificates
- publication drafts
- reactions

Committee users can see governance-wide records when their active committee profile permits it.

## Approval Rules

Approvals are immutable once votes are submitted.

Common governance patterns:

- Membership and publication approval: majority threshold, typically 3 of 5 committee approvals.
- Finance approval: position-based/unanimous governance, including Finance, Accountant, and President/Super Admin authority.
- Documents: approval required when `requires_approval=true` or when submitted into review.

## Role-Sensitive Rendering

Do not rely on role names only. Use the authenticated user payload plus failed-request handling.

Recommended frontend checks:

```ts
const canSeeFinance =
  user?.committee_position === "finance" ||
  user?.committee_position === "accountant" ||
  user?.committee_position === "president" ||
  user?.is_superuser === true;
```

Then still handle `403` from the API.
