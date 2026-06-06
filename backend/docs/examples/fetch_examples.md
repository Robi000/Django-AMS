# Fetch Examples

## Authenticated Request

```ts
async function apiFetch(path: string, options: RequestInit = {}) {
  const access = authStore.getAccessToken();
  const headers = new Headers(options.headers);
  headers.set("Accept", "application/json");
  if (access) {
    headers.set("Authorization", `Bearer ${access}`);
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...options,
    headers
  });

  if (response.status === 401) {
    await authStore.refreshToken();
    headers.set("Authorization", `Bearer ${authStore.getAccessToken()}`);
    return fetch(`${API_BASE_URL}${path}`, { ...options, headers });
  }

  return response;
}
```

## Login

```ts
const response = await fetch(`${API_BASE_URL}/auth/login/`, {
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify({
    email: "user@example.com",
    password: "StrongPassword123!"
  })
});

const data = await response.json();
```

## Filtering

```ts
const params = new URLSearchParams({
  status: "published",
  search: "climate",
  ordering: "-published_at"
});

const response = await apiFetch(`/publications/?${params}`);
const data = await response.json();
```

## Upload with Fetch

```ts
const form = new FormData();
form.append("file", file);
form.append("change_summary", "Updated version");

const response = await apiFetch(`/documents/${documentId}/versions/`, {
  method: "POST",
  body: form
});
```

Do not set `Content-Type` manually for `FormData`.

## Blob Download

```ts
const response = await apiFetch(`/finance/receipts/${receiptId}/download/`);
const blob = await response.blob();
const url = URL.createObjectURL(blob);
```
