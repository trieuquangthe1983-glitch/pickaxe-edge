# Payments for a Vietnam-based seller — no PayPal required

> **UPDATE — Lemon Squeezy does NOT support Vietnam sellers** (identity
> verification fails for VN). Same for Stripe/Paddle/Polar. Don't fight it.
> The working rails for a VN crypto seller are:
> - **Rail C — USDT on-chain** (international buyers, KYC-free) — see
>   `docs/PAYMENTS_CRYPTO.md`. **This is the recommended cross-border rail.**
> - **Rail B — VietQR** (Vietnamese buyers, 0% fee) — below, still valid.
> - Rail A (Lemon Squeezy) below is kept for reference but is NOT usable from
>   Vietnam. Skip it.


The blocker with Gumroad was payout: Gumroad pays international sellers via
PayPal, and PayPal + VPBank verification is painful. This guide sets up two
PayPal-free rails:

- **Rail A — Lemon Squeezy + Wise** (international buyers, automated). Money
  flows: buyer card -> Lemon Squeezy -> Wise USD balance -> withdraw to VPBank
  (VND). LS is Merchant of Record (handles global tax) and signs webhooks.
- **Rail B — VietQR bank transfer** (Vietnamese buyers, manual). Buyer
  transfers VND straight to your VPBank account via a QR code; you issue the
  token with the CLI. Zero platform fee.

Both deliver the exact same refresh token, so `/Pack_Refresh` and
`/Buyer_Dashboard` work identically no matter which rail made the sale.

---

## Rail A — Lemon Squeezy + Wise (recommended primary rail)

### Step 1: Open a Wise account (~15 min, the payout destination)

1. Sign up at https://wise.com (Personal account is fine to start).
2. Verify identity (passport/CCCD) — usually approved same day.
3. Open a **USD balance** (Wise -> Balances -> Add -> USD). You get USD
   account details (routing + account number) — this is what Lemon Squeezy pays.
4. Confirm you can **withdraw Wise -> VPBank**: Wise -> Send -> recipient
   Vietnam/VND -> your VPBank account. Wise supports VND payout to Vietnamese
   banks; fee ~0.5%, far below PayPal's ~7%.

### Step 2: Create a Lemon Squeezy store (~15 min)

1. Sign up at https://lemonsqueezy.com -> create a Store.
2. Settings -> Payouts -> connect your **Wise** account (LS lists Wise as a
   payout method). Payouts are automatic on a schedule.
3. Settings -> Stores -> fill tax/business info (LS handles VAT remittance for
   you as Merchant of Record — you do NOT file W-8BEN).

### Step 3: Create the 6 pack products (+ refresh)

For each pack, **use these exact product names** so the default webhook map
resolves them (or override via env, see Step 5):

| Product name (exact) | Niche | Price |
| --- | --- | --- |
| `Crypto Trading Content Arbitrage Pack` | crypto_trading | $99 |
| `AI Engineering Content Arbitrage Pack` | ai_engineering | $99 |
| `Indie SaaS Content Arbitrage Pack` | indie_saas | $99 |
| `Longevity Content Arbitrage Pack` | longevity | $99 |
| `Personal Finance Content Arbitrage Pack` | personal_finance | $99 |
| `Home Automation Content Arbitrage Pack` | home_automation | $99 |
| `Pack Refresh (90 days)` | (pass niche in custom data) | $49 |

Product type: **Digital product / Single payment**. Leave the file empty —
the webhook delivers the token by email.

> Cleanest niche mapping: in the product's checkout settings, add **custom
> data** `niche = crypto_trading` (etc.). The webhook reads `custom_data.niche`
> first and falls back to the product name. For the Refresh product, custom
> data is the ONLY way to know the niche, so set it per checkout/variant.

### Step 4: Point the webhook at your Render service

1. Lemon Squeezy -> Settings -> **Webhooks** -> Add endpoint.
2. URL: `https://pickaxe-edge-webhook.onrender.com/webhooks/lemonsqueezy`
3. Signing secret: generate a strong one and paste it here.
4. Events: check **order_created** (and **subscription_payment_success** if you
   later sell subscriptions).
5. Save.

### Step 5: Set env vars on Render

Render dashboard -> your webhook service -> Environment, add/update:

```
LEMONSQUEEZY_WEBHOOK_SECRET = <the signing secret from Step 4>
PACK_REFRESH_SECRET         = <same value as your Streamlit Cloud secret>
EMAIL_PROVIDER              = resend
RESEND_API_KEY              = re_xxx
RESEND_FROM_EMAIL           = packs@yourdomain.com
APP_URL                     = https://your-app.streamlit.app
# Optional — only if you used different product names than the defaults:
LS_PRODUCT_TO_NICHE_JSON    = {"Your Crypto Product":"crypto_trading", ...}
```

Save -> Render restarts. Verify:

```powershell
curl https://pickaxe-edge-webhook.onrender.com/health
# look for "lemonsqueezy_webhook_secret_set": true  and  "ok": true
```

### Step 6: Test with a real (or 100%-off) order

1. LS -> Discounts -> create a 100%-off code, 1 use.
2. Buy your own Crypto pack with it, using an email you can check.
3. Within ~1 min: token email arrives; Render logs show
   `token issued; email: sent`.
4. Paste the token at `https://your-app.streamlit.app/Pack_Refresh`.

Done — international buyers can now pay by card, and your revenue lands in
VPBank via Wise, with zero PayPal.

---

## Rail B — VietQR bank transfer (Vietnamese buyers, zero fee)

For VN buyers who prefer paying in VND by bank transfer (chuyển khoản), skip
all platforms: they scan a VietQR code, pay your VPBank account, send you the
receipt, and you issue the token by CLI.

### One-time: generate your VietQR

1. Easiest: https://vietqr.io or your VPBank app -> "Tài khoản" -> "Mã QR".
2. Encode: bank = `VPB` (VPBank), your account number, your account name.
   Optionally a fixed amount (e.g. 2,490,000 VND ~ $99) and a memo prefix.
3. Save the QR image. Put it on a simple "Buy" page or send it in DMs.

### Per sale (manual, ~1 minute)

1. Buyer scans QR, transfers VND, sends you a screenshot + their email.
2. You confirm the money landed in your VPBank app.
3. Issue the token:
   ```powershell
   $env:PACK_REFRESH_SECRET = "your-pack-secret"
   python scripts\issue_token.py buyer@example.com crypto_trading
   ```
4. Copy the printed block into an email/DM to the buyer with the
   `/Pack_Refresh` link.

### Suggested VND pricing (adjust to the USD/VND rate)

| Pack | USD | ~VND (rate 25,300) |
| --- | --- | --- |
| Vertical pack | $99 | 2,490,000 |
| Refresh | $49 | 1,240,000 |

Round to friendly numbers (2,490,000 / 1,240,000). Update when the rate moves.

> Honesty: Rail B is manual and VN-only, but it has **0% fees** and **instant
> settlement** to VPBank. Use it for your first Vietnamese customers and warm
> intros; use Rail A (Lemon Squeezy) for the global, automated funnel.

---

## Which rail for which buyer

| Buyer | Rail | Why |
| --- | --- | --- |
| International (US/EU crypto/AI/SaaS creators) | A — Lemon Squeezy | Card checkout, auto-delivery, LS handles tax |
| Vietnamese | B — VietQR | 0% fee, instant VND to VPBank, no card needed |
| You don't have Wise yet | B first | Start selling to VN buyers today; add Rail A when Wise is live |

## Cost comparison (per $99 sale)

| Rail | Platform fee | FX/withdraw | Net to VPBank |
| --- | --- | --- | --- |
| Gumroad + PayPal (old) | ~10% | ~7% | ~$75 |
| Lemon Squeezy + Wise | 5% + $0.50 | ~0.5% | ~$93 |
| VietQR direct | 0% | 0% | full (in VND) |
