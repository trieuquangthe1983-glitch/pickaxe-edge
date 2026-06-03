"""FastAPI server for Gumroad webhook handling.

Run locally:
    pip install -r requirements-webhook.txt
    $env:GUMROAD_WEBHOOK_SECRET = "..."
    $env:PACK_REFRESH_SECRET    = "..."
    uvicorn webhook_server.main:app --reload --port 8000

Deploy paths (see docs/DEPLOY.md):
- Render (recommended for paid plan): one-click web service
- Fly.io: `fly launch && fly deploy`
- Cloudflare Workers (free): rewrite in JS — out of scope here
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

# Make project root importable when launched via `uvicorn webhook_server.main:app`
ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from fastapi import FastAPI, Query, Request
from fastapi.responses import JSONResponse

from core.env_loader import load_dotenv
load_dotenv()
from core.webhook import DEFAULT_PRODUCT_TO_NICHE, handle_gumroad_ping
from core.webhook_lemonsqueezy import handle_lemonsqueezy_event
from webhook_server.email_provider import get_sender_from_env


def _resolve_ls_product_map() -> dict[str, str] | None:
    """Optional LS product-name -> niche override via LS_PRODUCT_TO_NICHE_JSON."""
    raw = os.environ.get("LS_PRODUCT_TO_NICHE_JSON", "").strip()
    if not raw:
        return None
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return {str(k): str(v) for k, v in parsed.items()}
    except Exception as e:
        print(f"WARNING: LS_PRODUCT_TO_NICHE_JSON invalid ({e}); using default.",
              file=sys.stderr)
    return None


def _resolve_product_map() -> dict[str, str]:
    """Read PRODUCT_TO_NICHE_JSON env var if set, else fall back to default.

    Example env value:
      {"my-crypto-pack-slug": "crypto_trading", "ai-pack-slug": "ai_engineering"}
    """
    raw = os.environ.get("PRODUCT_TO_NICHE_JSON", "").strip()
    if not raw:
        return DEFAULT_PRODUCT_TO_NICHE
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, dict):
            raise ValueError("must be a JSON object")
        return {str(k): str(v) for k, v in parsed.items()}
    except Exception as e:
        print(
            f"WARNING: PRODUCT_TO_NICHE_JSON set but invalid ({e}). "
            f"Falling back to DEFAULT_PRODUCT_TO_NICHE.",
            file=sys.stderr,
        )
        return DEFAULT_PRODUCT_TO_NICHE


app = FastAPI(
    title="PICKAXE-EDGE Gumroad Webhook",
    description="Receives Gumroad Ping notifications, issues refresh tokens, emails buyer.",
    version="0.1.0",
)


@app.get("/")
def root() -> dict:
    return {
        "service": "pickaxe-edge-webhook",
        "ok": True,
        "endpoints": {
            "health": "/health",
            "gumroad_ping": "POST /webhooks/gumroad?key=SECRET",
            "lemonsqueezy": "POST /webhooks/lemonsqueezy (X-Signature header)",
        },
    }


@app.get("/health")
def health() -> dict:
    pack_ok = bool(os.environ.get("PACK_REFRESH_SECRET"))
    hook_ok = bool(os.environ.get("GUMROAD_WEBHOOK_SECRET"))
    ls_ok = bool(os.environ.get("LEMONSQUEEZY_WEBHOOK_SECRET"))
    product_map = _resolve_product_map()
    return {
        # ok = token-signing secret present AND at least one sales rail configured
        "ok": pack_ok and (hook_ok or ls_ok),
        "pack_refresh_secret_set": pack_ok,
        "gumroad_webhook_secret_set": hook_ok,
        "lemonsqueezy_webhook_secret_set": ls_ok,
        "email_provider": os.environ.get("EMAIL_PROVIDER", "console"),
        "product_to_niche": product_map,
        "configured_via_env": bool(os.environ.get("PRODUCT_TO_NICHE_JSON")),
    }


@app.post("/webhooks/gumroad")
async def gumroad_ping(
    request: Request,
    key: str = Query("", description="Shared webhook secret"),
) -> JSONResponse:
    # Gumroad sends form-encoded payload
    form = await request.form()
    payload = {k: v for k, v in form.items()}

    result = handle_gumroad_ping(
        payload,
        shared_secret=os.environ.get("GUMROAD_WEBHOOK_SECRET", ""),
        submitted_secret=key,
        pack_secret=os.environ.get("PACK_REFRESH_SECRET", ""),
        expected_seller_id=os.environ.get("GUMROAD_SELLER_ID") or None,
        email_sender=get_sender_from_env(),
        app_url=os.environ.get("APP_URL", "https://YOUR-APP.streamlit.app"),
        product_to_niche=_resolve_product_map(),
        token_valid_days=int(os.environ.get("TOKEN_VALID_DAYS", "90")),
    )

    body = {
        "ok": result.ok,
        "reason": result.reason,
        "email": result.email,
        "niche": result.niche,
        # Do NOT echo the token in the response — Gumroad logs every webhook
        # response body, and tokens are bearer credentials. Email is the only
        # channel a token should ever leave this server through.
    }
    # Return 200 even on logical rejection so Gumroad doesn't retry forever;
    # but return 500 for real internal errors (missing secrets).
    status = 200 if result.ok else (
        500 if "not configured" in result.reason else 200
    )
    return JSONResponse(body, status_code=status)


@app.post("/webhooks/lemonsqueezy")
async def lemonsqueezy_webhook(request: Request) -> JSONResponse:
    # LS signs the RAW body — read bytes before any parsing.
    raw_body = await request.body()
    signature = request.headers.get("X-Signature", "")

    result = handle_lemonsqueezy_event(
        raw_body,
        signature,
        signing_secret=os.environ.get("LEMONSQUEEZY_WEBHOOK_SECRET", ""),
        pack_secret=os.environ.get("PACK_REFRESH_SECRET", ""),
        email_sender=get_sender_from_env(),
        app_url=os.environ.get("APP_URL", "https://YOUR-APP.streamlit.app"),
        product_to_niche=_resolve_ls_product_map(),
        token_valid_days=int(os.environ.get("TOKEN_VALID_DAYS", "90")),
    )
    body = {
        "ok": result.ok, "reason": result.reason,
        "email": result.email, "niche": result.niche,
        # token intentionally NOT echoed (bearer credential).
    }
    # 401 for bad signature (so LS surfaces it), 500 for missing config,
    # 200 otherwise (incl. ignored events) so LS doesn't retry forever.
    if not result.ok and "signature" in result.reason:
        status = 401
    elif not result.ok and "not configured" in result.reason:
        status = 500
    else:
        status = 200
    return JSONResponse(body, status_code=status)
