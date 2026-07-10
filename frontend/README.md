# Bike Fit Analyzer Frontend

Next.js App Router frontend for the Bike Fit Analyzer MVP.

## Local Development

Install dependencies:

```sh
pnpm install
```

Run the development server:

```sh
pnpm dev
```

Build for production:

```sh
pnpm build
```

Run TypeScript checks:

```sh
pnpm typecheck
```

## Environment

Copy `.env.example` to `.env` (or `.env.local`) and point it at the running backend.

```txt
NEXT_PUBLIC_API_URL=http://localhost:8000
```

The full flow — create session, upload video, extract and select frames, run analysis,
view the report, and compare two sessions — is implemented in `app/` and `lib/api.ts`
against the FastAPI backend documented in `docs/05-api-contract.md`.
