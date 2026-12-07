# OXIW Web

Independent Next.js frontend for OXIW. This branch is a parallel replacement; the current root `index.html` wrapper is intentionally preserved until a tested cutover.

## Stack

- Next.js App Router
- React and TypeScript (strict)
- Node.js 24
- Server-side Catalog Core API client

## Local development

1. Copy `.env.example` to `.env.local`.
2. Set `CATALOG_API_BASE_URL` to the public Catalog Core URL.
3. Run:

```bash
npm ci
npm run dev
```

Open http://localhost:3000.

## Environment

- `CATALOG_API_BASE_URL`: server-side Catalog Core base URL. Defaults to the current public service.
- `NEXT_PUBLIC_SITE_URL`: final public site URL; intentionally unset until the domain is selected.

## Current scope

Public home, movie/series listings, title search, content details, SEO metadata, and a health endpoint are included. Favorites, user accounts, wallet, payments, and Telegram account linking remain disabled until the authentication and Firestore ownership contracts are verified.

## Deployment

`render.staging.yaml` describes a separate free staging service. It is not applied automatically. Do not point the existing public domain to this application until acceptance tests pass and cutover is approved.
