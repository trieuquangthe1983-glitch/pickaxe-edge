# Crypto payments (USDT) — the cross-border rail for a VN seller

Western processors (Lemon Squeezy, Stripe, Paddle, Polar) won't onboard a
Vietnam-based seller. But you're a crypto trader selling to crypto-native
buyers, so accept **USDT to your own wallet** and off-ramp via P2P to VPBank.
No platform KYC gate, ~0% fees, settles to an address you control.

This is the same pattern as your crypto-reversal-bot license server
(USDT-BEP20 on-chain verify), reused here.

## How it works

1. Buyer sends USDT to your wallet (BSC or Polygon).
2. Buyer opens `/Pay_with_Crypto`, pastes their **tx hash + email + pack**.
3. The app verifies ON-CHAIN via BscScan/Polygonscan that the tx is confirmed,
   is a USDT transfer TO your address, and amount >= pack price.
4. The tx hash is marked used (anti-replay) and the buyer gets the SAME refresh
   token as every other rail — Pack_Refresh / Buyer_Dashboard work unchanged.

## Setup (one-time, ~15 min)

### Step 1 — Pick a chain + have a wallet

Recommended: **BSC** (BEP20) or **Polygon** — cheap fees, fast, ubiquitous on
exchanges. Use a wallet you control (MetaMask, Trust, or an exchange deposit
address you can withdraw from). Get your receiving address (`0x...`).

> Note: USDT decimals differ by chain (BSC = 18, Polygon/Ethereum = 6). The
> verifier reads decimals from the chain, so you don't configure that.

### Step 2 — Get a free block-explorer API key

- BSC: https://bscscan.com -> sign up -> API Keys -> create one.
- Polygon: https://polygonscan.com -> same.
Free tier (5 req/sec) is plenty.

### Step 3 — Set env / secrets

On Streamlit Cloud (Settings -> Secrets) AND/OR Render:
```toml
CRYPTO_RECEIVING_ADDRESS = "0xYourWalletAddress"
CRYPTO_CHAIN             = "bsc"          # or "polygon"
EXPLORER_API_KEY         = "your_bscscan_or_polygonscan_key"
CRYPTO_MIN_CONFIRMATIONS = "6"
PACK_REFRESH_SECRET      = "same-secret-as-everywhere"
# Optional, for the email receipt:
APP_URL                  = "https://your-app.streamlit.app"
EMAIL_PROVIDER           = "resend"
RESEND_API_KEY           = "re_xxx"
RESEND_FROM_EMAIL        = "packs@yourdomain.com"
```

> **Anti-replay needs a persistent DB.** `used_payments` lives in the SQLite
> file at `PICKAXE_DB_PATH`. Streamlit Cloud disk is EPHEMERAL — on restart the
> used-tx list is lost, so a tx could be redeemed again. For real protection,
> run the verification where the DB persists: locally, on Render with a disk,
> or just verify manually with the CLI (below). Practically: a tx pays once and
> maps to one email; the main risk is a buyer re-submitting the same hash, which
> only re-issues THEIR own token — low harm. Watch for strangers reusing a
> public hash; the CLI + your eyes catch that at low volume.

### Step 4 — Test

The buyer-facing page is `/Pay_with_Crypto`. For your own check, do a tiny real
transfer (e.g. send 1 USDT to yourself), then:
```powershell
$env:CRYPTO_RECEIVING_ADDRESS="0xYourWallet"; $env:CRYPTO_CHAIN="bsc"
$env:EXPLORER_API_KEY="key"; $env:PACK_REFRESH_SECRET="secret"
python scripts\verify_crypto_payment.py 0xYOURTXHASH you@email.com crypto_trading
```
(For a 1-USDT test against a $99 pack it will say "amount too low" — that's
correct; it proves the chain lookup works. Use a real 99-USDT tx to fully pass.)

## Manual / backup rail (CLI)

If a buyer DMs you a tx hash, or the web page is down, issue the token by hand:
```powershell
python scripts\verify_crypto_payment.py <tx_hash> <buyer_email> <niche>
```
It verifies on-chain, records the tx, and prints the token + Pack_Refresh link
to send the buyer.

## Off-ramp USDT -> VPBank (VND)

You already know this flow:
1. Move received USDT to Binance / OKX.
2. P2P sell USDT for VND -> bank transfer to your VPBank account.
3. Or use a VN OTC desk for larger amounts.

Fees: typically 0–0.3% on P2P, far below PayPal (~7%) or card processors.

## Pricing shown to buyers

The `/Pay_with_Crypto` page shows the USD price (= USDT amount) and the ~VND
equivalent. Buyers send the exact USDT amount; a 0.5-USDT shortfall tolerance
absorbs rounding.

## Honest trade-offs

- **Friction:** crypto checkout is higher-friction than a card form for
  non-crypto buyers. But your packs target crypto/AI/SaaS creators — most can
  pay USDT easily, and for the crypto pack specifically it's a non-issue.
- **No chargebacks:** a plus (no fraud reversals) and a minus (you handle
  refunds manually if you offer them).
- **Volatility:** USDT is a stablecoin (~$1), so no price risk between sale and
  off-ramp beyond the few % P2P spread.
- **Wrong-network risk:** warn buyers prominently to use the exact chain — the
  page does this. Funds sent on the wrong network can be lost.
