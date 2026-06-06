# Mobile Integration Guide

This guide targets React Native, Flutter, native iOS, and native Android clients.

## Token Storage

Use secure platform storage:

- iOS: Keychain
- Android: Keystore-backed encrypted storage
- React Native: secure storage library backed by Keychain/Keystore
- Flutter: `flutter_secure_storage` or equivalent

Recommended:

- Access token in memory.
- Refresh token in secure storage.
- On app foreground, refresh if the access token is near expiry.

## Network Handling

Mobile networks fail often. Treat network failure differently from API rejection:

- Network timeout: allow retry.
- `400`: fix payload.
- `401`: refresh or login.
- `403`: show permission message.
- `409`/workflow conflict if introduced later: refetch the record.

## Pagination

For mobile lists:

- request smaller `page_size` values
- prefetch the next page near scroll end
- cache by query string
- clear list cache after writes that affect the list

## Uploads

Use multipart upload APIs and background upload where available.

Mobile file pickers may produce inconsistent MIME types. Send the file and let backend validation decide.

## Downloads

Protected files must be downloaded through the API with bearer tokens.

Store downloaded documents only if the app has a clear offline security policy. Sensitive governance documents and finance attachments should not be cached indefinitely.

## Offline Caching

Safe to cache briefly:

- public jobs
- published public publications
- own certificates metadata
- dashboard summaries for display-only mode

Avoid offline mutation for:

- approval votes
- finance actions
- certificate revocation
- document uploads

Those operations are governance-sensitive and should require a live backend response.
