# Axios Examples

Assume:

```ts
const API_BASE_URL = "http://localhost:8000/api/v1";
```

## API Client with Refresh

```ts
import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL,
  timeout: 30000
});

api.interceptors.request.use((config) => {
  const access = authStore.getAccessToken();
  if (access) {
    config.headers.Authorization = `Bearer ${access}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;
    if (error.response?.status !== 401 || original._retry) {
      throw error;
    }

    original._retry = true;
    await authStore.refreshToken();
    original.headers.Authorization = `Bearer ${authStore.getAccessToken()}`;
    return api(original);
  }
);
```

## Login

```ts
const response = await api.post("/auth/login/", {
  email: "user@example.com",
  password: "StrongPassword123!"
});

authStore.setTokens(response.data.access, response.data.refresh);
authStore.setUser(response.data.user);
```

## Paginated List

```ts
const response = await api.get("/members/", {
  params: {
    page: 1,
    page_size: 20,
    status: "active",
    ordering: "member_number"
  }
});

const members = response.data.results;
```

## Submit Approval Vote

```ts
await api.post("/approvals/vote/", {
  approval_request: approvalRequestId,
  decision: "approve",
  comments: "Approved after review."
});
```

## Upload Document

```ts
const form = new FormData();
form.append("title", "Governance Policy");
form.append("category", categoryId);
form.append("file", file);
form.append("change_summary", "Initial version");
form.append("requires_approval", "true");

await api.post("/documents/", form, {
  headers: { "Content-Type": "multipart/form-data" },
  onUploadProgress: (event) => {
    const progress = Math.round((event.loaded * 100) / (event.total ?? 1));
    setUploadProgress(progress);
  }
});
```

## Secure Download

```ts
const response = await api.get(`/documents/${documentId}/download/`, {
  responseType: "blob"
});

const url = URL.createObjectURL(response.data);
const anchor = document.createElement("a");
anchor.href = url;
anchor.download = "document.pdf";
anchor.click();
URL.revokeObjectURL(url);
```

## CSV Export

```ts
const response = await api.get("/reports/exports/csv/", {
  params: { export_type: "membership" },
  responseType: "blob"
});

const filename = "membership-report.csv";
const url = URL.createObjectURL(response.data);
const anchor = document.createElement("a");
anchor.href = url;
anchor.download = filename;
anchor.click();
URL.revokeObjectURL(url);
```
