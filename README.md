# OXIW Web

Independent Next.js frontend for OXIW. The current root `index.html` wrapper is intentionally preserved until the replacement passes acceptance tests and a production cutover is approved.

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
- `NEXT_PUBLIC_SITE_URL`: site origin used for canonical URLs and sitemap metadata. Staging is configured with its Render URL; the final production domain remains undecided.

## Current scope

Public home, movie/series listings, title search, content details, SEO metadata, Open Graph image, and health endpoints are included. Favorites, user accounts, wallet, payments, and Telegram account linking remain disabled until the authentication and Firestore ownership contracts are verified.

## Deployment

The staging service has been provisioned and is live at https://oxiw-web-staging-80d1.onrender.com. It deploys commits from `main` automatically. The Render Blueprint auto-sync is paused, so infrastructure changes require an intentional sync.

Render Free web services share 750 instance hours per workspace each month; exhausting that allowance suspends all Free web services in the workspace. See [Render Free service limits](https://render.com/docs/free). Do not point the existing public domain to this application until acceptance tests pass and cutover is approved.
