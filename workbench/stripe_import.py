"""Retrieve sandbox PaymentIntents with explicit metadata.instalment. Never issue API writes."""

import os, json, datetime


def convert(obj):
    if obj["livemode"] or obj["currency"] != "gbp":
        raise ValueError("Only GBP test payments supported")
    kind = {
        "succeeded": "paid",
        "processing": "pending",
        "requires_payment_method": "failed",
    }.get(obj["status"])
    if not kind:
        raise ValueError("Unsupported payment state " + obj["status"])
    return {
        "event_id": obj["id"] + ":" + kind,
        "instalment": obj["metadata"]["instalment"],
        "pence": obj["amount_received"] if kind == "paid" else obj["amount"],
        "kind": kind,
        "transaction": obj["id"],
        "date": str(
            datetime.datetime.fromtimestamp(
                obj["created"], datetime.timezone.utc
            ).date()
        ),
    }


if __name__ == "__main__":
    import stripe

    key = os.environ["STRIPE_TEST_KEY"]
    if not key.startswith(("sk_test_", "rk_test_")):
        raise ValueError("Test key required")
    client = stripe.StripeClient(key)
    print(
        json.dumps(
            [
                convert(pi)
                for pi in client.v1.payment_intents.list(
                    params={"limit": 100}
                ).auto_paging_iter()
                if pi.metadata.get("instalment")
            ],
            indent=2,
        )
    )
