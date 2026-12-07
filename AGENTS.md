# OXIW Web Engineering Rules

- Use Next.js App Router, TypeScript strict mode, and Node.js 24.
- The Catalog Core API is the only public content source. Never access Google Sheets or Firestore from the browser.
- Keep API base URLs in server-side environment variables; never expose credentials in NEXT_PUBLIC variables.
- Preserve Persian RTL, keyboard accessibility, responsive layouts, and accessible loading/error/empty states.
- Do not implement legacy password authentication or trust localStorage as an identity source.
- Do not connect favorites, wallet, payment, or Telegram account linking until a server-verified identity contract is approved and tested.
- Do not remove the legacy root index.html or change the live site until the replacement has been tested on a separate staging URL and cutover is approved.
- Run npm run typecheck and npm run build before opening a PR.
- Do not deploy production from this branch.
