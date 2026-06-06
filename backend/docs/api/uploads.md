# Uploads and Secure Downloads

Uploads use `multipart/form-data`. Protected downloads are streamed through API endpoints.

## Critical Rule

Do not use raw media URLs for protected files.

Documents, finance attachments, and generated receipt files must be accessed through API endpoints so the backend can enforce permissions and audit access.

## Multipart Upload Example

```http
POST /api/v1/documents/
Authorization: Bearer <access>
Content-Type: multipart/form-data
```

Fields:

```text
title=Governance Policy
description=Updated policy document
category=<category_uuid>
file=<binary file>
change_summary=Initial version
requires_approval=true
visibility_level=committee_only
allow_download=true
allow_version_history=true
```

## Axios Upload

```ts
const form = new FormData();
form.append("title", "Governance Policy");
form.append("category", categoryId);
form.append("file", file);
form.append("change_summary", "Initial version");

await api.post("/documents/", form, {
  headers: { "Content-Type": "multipart/form-data" },
  onUploadProgress: (event) => {
    const percent = Math.round((event.loaded * 100) / (event.total ?? 1));
    setProgress(percent);
  },
});
```

## Fetch Upload

```ts
const form = new FormData();
form.append("file", file);
form.append("change_summary", "Second version");

await fetch(`${API_BASE_URL}/documents/${documentId}/versions/`, {
  method: "POST",
  headers: {
    Authorization: `Bearer ${accessToken}`
  },
  body: form
});
```

Do not manually set `Content-Type` with `fetch` when using `FormData`; the browser will add the multipart boundary.

## Secure Download Example

```ts
const response = await api.get(`/documents/${documentId}/download/`, {
  responseType: "blob"
});

const blob = new Blob([response.data]);
const url = window.URL.createObjectURL(blob);
const anchor = document.createElement("a");
anchor.href = url;
anchor.download = "document.pdf";
anchor.click();
window.URL.revokeObjectURL(url);
```

## Upload Validation

The backend validates:

- file size
- extension
- safe file names
- document-specific allowed file types
- authenticated uploader
- object permissions

Common upload errors:

```json
{
  "file": ["Unsupported file extension."]
}
```

## Protected File Endpoints

| File type | Endpoint |
| --- | --- |
| Document current version | `GET /api/v1/documents/{id}/download/` |
| Document new version upload | `POST /api/v1/documents/{id}/versions/` |
| Finance attachment download | `GET /api/v1/finance/attachments/{id}/download/` |
| Receipt download | `GET /api/v1/finance/receipts/{id}/download/` |
| Certificate QR image | returned in certificate metadata when available |

## Mobile Upload Guidance

- Use background upload APIs for large files.
- Retry only after checking whether the upload created a record.
- Keep upload progress separate from business workflow status.
- Expect mobile file pickers to return MIME types inconsistently; rely on backend validation.
