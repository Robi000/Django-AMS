# Mobile Examples

## React Native Token Storage Sketch

```ts
import * as SecureStore from "expo-secure-store";

await SecureStore.setItemAsync("refresh_token", refreshToken);
const refresh = await SecureStore.getItemAsync("refresh_token");
```

Keep access tokens in memory and refresh on app foreground.

## Flutter Request Sketch

```dart
final response = await http.get(
  Uri.parse('$baseUrl/certificates/my/'),
  headers: {
    'Authorization': 'Bearer $accessToken',
    'Accept': 'application/json',
  },
);
```

## Certificate QR Verification

Public QR scanning does not require login:

```ts
const response = await fetch(`${API_BASE_URL}/certificates/verify/${qrToken}/`);
const result = await response.json();

if (result.is_valid) {
  showValidCertificate(result);
} else {
  showInvalidCertificate(result.status);
}
```

## Mobile Pagination

```ts
let nextUrl: string | null = `${API_BASE_URL}/jobs/?published_only=true&page_size=10`;

async function loadMore() {
  if (!nextUrl) return;
  const response = await fetch(nextUrl);
  const data = await response.json();
  nextUrl = data.next;
  appendJobs(data.results);
}
```

## Mobile Upload

Use platform file picker output and multipart upload. Do not attempt offline approval votes or finance actions.

```ts
const form = new FormData();
form.append("file", {
  uri: pickedFile.uri,
  name: pickedFile.name,
  type: pickedFile.mimeType ?? "application/octet-stream"
} as any);
form.append("change_summary", "Uploaded from mobile");
```
