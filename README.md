# Kamlar — Warm Editorial Storefront, Safaricom M-Pesa STK Push & 6-Agent AI Workforce

Built by **Meshlink SOLUTIONS** (`meshlinksolutions@gmail.com`).

## 6 Full-Time AI Employees
1. **Zuri** — Head of Client Concierge
2. **Kofi** — Inventory & Stock Controller
3. **Amara** — Pricing & Growth Strategist
4. **Tariq** — M-Pesa & Ledger Specialist
5. **Nia** — Brand Story & Merchandiser
6. **Baraka** — Logistics & Dispatch Lead

## Render Environment Variables (Safaricom Daraja + Sole-Admin HQ)
Set these in **Render Dashboard -> Environment**:
- `KAMLAR_ADMIN_KEY`: Your Sole-Admin passcode (default `kamlar-admin-2026`)
- `MPESA_ENV`: `sandbox` or `production`
- `MPESA_SHORTCODE`: Paybill or Till shortcode (`174379` for Daraja sandbox)
- `MPESA_CONSUMER_KEY`: Safaricom Daraja Consumer Key
- `MPESA_CONSUMER_SECRET`: Safaricom Daraja Consumer Secret
- `MPESA_PASSKEY`: Safaricom Lipa Na M-Pesa Online Passkey
- `MPESA_CALLBACK_URL`: `https://<your-service>.onrender.com/api/mpesa/callback`
