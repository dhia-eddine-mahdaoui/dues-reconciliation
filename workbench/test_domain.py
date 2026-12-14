from domain import schedule, reconcile, SAMPLE
from stripe_import import convert
import pytest


def test_split():
    rows = list(schedule(dict(id="X", start="2024-01-31", instalments=3, pence=100)))
    assert (
        sum(x[2] for x in rows) == 100 and rows[1][1].day == 29 and rows[2][1].day == 31
    )


def test_replay():
    assert reconcile(SAMPLE)["metrics"]["Replays excluded"] == 1


def test_partial_refund():
    r = reconcile(SAMPLE)
    assert r["metrics"]["Outstanding"] == "£85.00"
    assert r["rows"][-1]["finding"] == "Review refund"


def test_conflicting_event():
    with pytest.raises(ValueError):
        reconcile(
            SAMPLE | {"events": SAMPLE["events"] + [SAMPLE["events"][0] | {"pence": 1}]}
        )


def test_payment_duplicate():
    r = reconcile(
        SAMPLE
        | {"events": SAMPLE["events"] + [SAMPLE["events"][0] | {"event_id": "other"}]}
    )
    assert r["metrics"]["Replays excluded"] == 2


def test_live():
    with pytest.raises(ValueError):
        convert({"livemode": True})


def test_sandbox():
    row = convert(
        dict(
            livemode=False,
            currency="gbp",
            status="succeeded",
            id="pi_1",
            metadata={"instalment": "A/1"},
            amount_received=1999,
            created=1767225600,
        )
    )
    assert row["pence"] == 1999 and row["kind"] == "paid"


def test_mixed_currency():
    with pytest.raises(ValueError):
        reconcile(SAMPLE | {"events": [SAMPLE["events"][0] | {"currency": "cad"}]})
