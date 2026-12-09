# Developer setup — OXIW Web

## Runtime

- Node.js 24 (repository `.nvmrc`; package engine is `>=24 <25`).
- npm 11 as specified by `package.json`.
- Catalog Core API reachable from the development machine.

## First run

```bash
git clone https://github.com/VanArya/Oxiw.git
cd Oxiw
git switch feature/independent-nextjs-site
npm ci
cp .env.example .env.local
```

Set `CATALOG_API_BASE_URL` in `.env.local` to the intended Catalog Core base URL. Set `NEXT_PUBLIC_SITE_URL` only when a canonical public URL has been approved. Never commit `.env.local`.

```bash
npm run dev
```

Open `http://localhost:3000`.

## Checks

```bash
npm run typecheck
npm run build
npm audit
```

## Architecture and safety notes

- The application is an independent Next.js frontend and calls Catalog Core through the server-side API client.
- The legacy root `index.html` wrapper remains the current public path until a separately approved and tested cutover.
- Account, favorites, wallet, payment, and Telegram-linking flows must remain disabled until their authentication and ownership contracts are verified.
- Do not deploy the staging blueprint without reviewing Render Free workspace-hour usage.
- Never put service credentials, API secrets, or private environment values in source control or issue/PR text.

## Branch and release workflow

Follow [CONTRIBUTING.md](../CONTRIBUTING.md). Use a short-lived branch and PR into `main`. The current independent-site branch is still divergent from `main`; this guide does not authorize merging it or switching the public domain.
