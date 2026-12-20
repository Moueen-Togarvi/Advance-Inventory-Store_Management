# StockPilot setup

## Local development

```bash
npm install
cp .env.example .env
npm run dev
```

## Neon database

Set `DATABASE_URL` in `.env`, then run:

```bash
npx prisma migrate dev --name inventory_foundation
npx prisma generate
npm run db:seed
```

Seed accounts:

- Admin: `admin@stockpilot.local` / `Admin123!`
- Staff: `staff@stockpilot.local` / `Staff123!`

## Implemented routes

- `/` dashboard
- `/login` authentication screen
- `/pos` point of sale
- `/products` product catalog
- `/customers` customer credit ledger
- `/purchases` purchase overview
- `/api/products` product API
- `/api/sales` atomic sale API
- `/api/auth/login` login API
- `/api/auth/logout` logout API

## Credential-dependent integrations

The following are configured by environment variables and can be enabled when credentials are available:

- Neon PostgreSQL
- Cloudinary product images
- Password reset email provider
- Vercel production deployment

Cloudinary image uploads use `POST /api/uploads/cloudinary` with a base64 data URL in the `file` field. Configure the cloud name and unsigned upload preset before using the endpoint.

## Final hardening before production

- Replace development password hashing with Argon2 or bcrypt.
- Add route-level role guards for Admin and Staff.
- Connect purchase, return, repayment, and report forms to their API endpoints.
- Add automated stock, payment, ledger, and authorization tests.
