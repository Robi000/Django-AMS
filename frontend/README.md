# Association Management System Frontend

Production-ready Vite React authentication and lightweight protected dashboard foundation for the Association Management System.

## Commands

```bash
npm install
npm run dev
npm run lint
npm run build
```

The local API base URL is configured in `.env`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
```

## Source Structure

```txt
src/
|-- api/              Axios clients, auth header injection, refresh retry
|-- app/              App-level providers
|-- components/       Reusable form, loading, and dashboard UI components
|-- config/           Environment normalization
|-- constants/        API, auth, and dashboard navigation constants
|-- hooks/            Auth bootstrap, mutations, session events
|-- layouts/          Guest auth layout and protected dashboard layout
|-- pages/            Login, register, forgot password, dashboard pages
|-- routes/           Lazy route config, route guards, dashboard routes
|-- services/         Auth API service and token persistence
|-- store/            Zustand auth store and tiny dashboard UI store
|-- utils/            Error parser and toast helpers
|-- App.jsx
|-- main.jsx
```

## Auth Flow

- Login calls `POST /api/v1/auth/login/`, stores access token, refresh token, and the backend user object in the Zustand auth store and browser storage.
- Register calls `POST /api/v1/auth/register/`, shows a success toast, and returns the user to login.
- Forgot password calls `POST /api/v1/auth/password-reset/request/` and always shows the safe account-neutral message.
- Logout calls `POST /api/v1/auth/logout/` when possible, then clears the frontend session even if the API call fails.

## Session Strategy

The backend returns JWTs directly to the SPA, so this frontend persists one normalized auth session in `localStorage` to support page refresh and browser restart. Startup verification calls `POST /api/v1/auth/token/verify/`; if that fails, the app tries `POST /api/v1/auth/token/refresh/`. If refresh fails, the session is cleared and the user is returned to login.

## Token Refresh

Axios response interceptors handle expired access tokens. A single shared refresh promise prevents duplicate refresh requests when multiple API calls receive `401` at the same time. After refresh succeeds, the original request is retried with the new access token.

## Routes

- Guest routes: `/login`, `/register`, `/forgot-password`
- Protected routes: `/dashboard`, `/dashboard/membership`, `/dashboard/publications`, `/dashboard/jobs`, `/dashboard/certificates`, `/dashboard/finance`, `/dashboard/documents`
- Authenticated users visiting guest routes redirect to `/dashboard`
- Unauthenticated users visiting protected routes redirect to `/login`

## Dashboard

The dashboard uses a responsive sidebar layout without UI libraries, icon packages, charts, images, or animation libraries. Desktop uses a persistent sidebar that collapses from `260px` to `72px`. Mobile uses an off-canvas drawer animated with `transform`.

Membership has its own page component at `src/pages/dashboard/MembershipPage.jsx` so the largest future module can grow without changing the generic coming-soon placeholder used by the other modules.
