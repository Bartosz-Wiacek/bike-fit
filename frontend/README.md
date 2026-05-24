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

Copy `.env.example` to `.env.local` when local backend integration starts.

```txt
NEXT_PUBLIC_API_URL=http://localhost:8000
```

Real upload and backend API integration are intentionally not implemented in this scaffold.
