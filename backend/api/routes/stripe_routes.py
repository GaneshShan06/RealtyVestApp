"""
api.routes.stripe_routes
=========================
Stripe Checkout + webhook endpoints.

Endpoints:
    POST /api/stripe/create-checkout-session  — auth required; returns {checkout_url}
    POST /api/stripe/webhook                  — no auth; Stripe signature verified

Webhook events handled:
    checkout.session.completed  → upsert subscription: plan='pro', store customer/sub IDs
    customer.subscription.updated  → sync status changes
    customer.subscription.deleted  → downgrade to free
    invoice.payment_failed         → set status='past_due'
"""

from __future__ import annotations

import os
from datetime import datetime, timezone

import stripe
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from api.middleware.auth import require_user, _get_client

router = APIRouter(prefix="/stripe", tags=["stripe"])

# ── Stripe client ──────────────────────────────────────────────────────────

def _get_stripe():
    key = os.getenv("STRIPE_SECRET_KEY", "")
    if not key or key == "sk_test_REPLACE_ME":
        raise HTTPException(
            status_code=503,
            detail="Stripe is not configured. Set STRIPE_SECRET_KEY in backend/.env",
        )
    stripe.api_key = key
    return stripe


PRICE_IDS = {
    "monthly": os.getenv("STRIPE_PRO_MONTHLY_PRICE_ID", ""),
    "annual":  os.getenv("STRIPE_PRO_ANNUAL_PRICE_ID", ""),
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


# ── Create checkout session ────────────────────────────────────────────────

class CheckoutRequest(BaseModel):
    billing:     str   # 'monthly' | 'annual'
    success_url: str
    cancel_url:  str


class CheckoutResponse(BaseModel):
    checkout_url: str


@router.post("/create-checkout-session", response_model=CheckoutResponse)
async def create_checkout_session(
    body: CheckoutRequest,
    user=Depends(require_user),
):
    _get_stripe()

    price_id = PRICE_IDS.get(body.billing)
    if not price_id or price_id.startswith("price_REPLACE"):
        raise HTTPException(
            status_code=503,
            detail=f"Stripe price ID for '{body.billing}' is not configured. "
                   "Add STRIPE_PRO_MONTHLY_PRICE_ID / STRIPE_PRO_ANNUAL_PRICE_ID to backend/.env",
        )

    # Look up existing Stripe customer so we don't create duplicates
    sb       = _get_client()
    sub_row  = (
        sb.table("subscriptions")
          .select("stripe_customer_id")
          .eq("user_id", user.id)
          .maybeSingle()
          .execute()
    )
    existing_customer = (sub_row.data or {}).get("stripe_customer_id")

    session_params: dict = {
        "mode":               "subscription",
        "line_items":         [{"price": price_id, "quantity": 1}],
        "client_reference_id": user.id,
        "success_url":        body.success_url,
        "cancel_url":         body.cancel_url,
        "metadata":           {"user_id": user.id},
    }
    if existing_customer:
        session_params["customer"] = existing_customer
    else:
        session_params["customer_email"] = getattr(user, "email", None)

    try:
        session = stripe.checkout.Session.create(**session_params)
    except stripe.StripeError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    return CheckoutResponse(checkout_url=session.url)


# ── Webhook ────────────────────────────────────────────────────────────────

@router.post("/webhook", status_code=200)
async def stripe_webhook(request: Request):
    webhook_secret = os.getenv("STRIPE_WEBHOOK_SECRET", "")
    if not webhook_secret or webhook_secret == "whsec_REPLACE_ME":
        raise HTTPException(status_code=503, detail="Stripe webhook secret not configured.")

    payload   = await request.body()
    sig_header = request.headers.get("stripe-signature", "")

    _get_stripe()

    try:
        event = stripe.Webhook.construct_event(payload, sig_header, webhook_secret)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Invalid payload") from exc
    except stripe.SignatureVerificationError as exc:
        raise HTTPException(status_code=400, detail="Invalid signature") from exc

    sb = _get_client()

    # ── checkout.session.completed ─────────────────────────────────────────
    if event["type"] == "checkout.session.completed":
        session     = event["data"]["object"]
        user_id     = session.get("client_reference_id") or (session.get("metadata") or {}).get("user_id")
        customer_id = session.get("customer")
        sub_id      = session.get("subscription")

        if user_id and customer_id:
            sb.table("subscriptions").upsert({
                "user_id":                user_id,
                "stripe_customer_id":     customer_id,
                "stripe_subscription_id": sub_id,
                "plan":       "pro",
                "status":     "active",
                "updated_at": _now_iso(),
            }, on_conflict="user_id").execute()

    # ── customer.subscription.updated ─────────────────────────────────────
    elif event["type"] == "customer.subscription.updated":
        sub         = event["data"]["object"]
        customer_id = sub.get("customer")
        raw_status  = sub.get("status", "active")  # 'active' | 'past_due' | 'canceled' | ...
        plan        = "pro" if raw_status in ("active", "trialing") else "free"
        status      = raw_status if raw_status in ("active", "past_due", "cancelled") else "active"

        if customer_id:
            sb.table("subscriptions").update({
                "plan":       plan,
                "status":     status,
                "updated_at": _now_iso(),
            }).eq("stripe_customer_id", customer_id).execute()

    # ── customer.subscription.deleted ─────────────────────────────────────
    elif event["type"] == "customer.subscription.deleted":
        sub         = event["data"]["object"]
        customer_id = sub.get("customer")

        if customer_id:
            sb.table("subscriptions").update({
                "plan":       "free",
                "status":     "cancelled",
                "updated_at": _now_iso(),
            }).eq("stripe_customer_id", customer_id).execute()

    # ── invoice.payment_failed ─────────────────────────────────────────────
    elif event["type"] == "invoice.payment_failed":
        invoice     = event["data"]["object"]
        customer_id = invoice.get("customer")

        if customer_id:
            sb.table("subscriptions").update({
                "status":     "past_due",
                "updated_at": _now_iso(),
            }).eq("stripe_customer_id", customer_id).execute()

    return {"received": True}
