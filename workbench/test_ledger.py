import pytest
import store
from domain import reconcile, SAMPLE


def test_balance():
    r = reconcile(SAMPLE | {"recorded": {"A103/1": 0}})
    assert r["rows"][0]["difference"] == 2000 and r["rows"][0]["issue"]
    assert not reconcile(SAMPLE | {"recorded": {"A103/1": 2000}})["rows"][0]["issue"]


def test_refund_replay_and_order():
    events = SAMPLE["events"]
    refund = events[-1] | {"against": "p4"}
    result = reconcile(SAMPLE | {"events": [refund, refund, *events[:-1]]})
    assert result["rows"][-1]["net"] == 3600
    for event in [
        refund | {"against": "p1"},
        refund | {"against": "missing"},
        refund | {"pence": 3900},
    ]:
        with pytest.raises(ValueError):
            reconcile(
                SAMPLE
                | {
                    "events": [
                        *events[:-1],
                        refund,
                        event | {"event_id": "another", "transaction": "other"},
                    ]
                }
            )


def test_old_total_cannot_be_approved(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path)
    old = store.submit(SAMPLE | {"recorded": {"A103/1": 0}})
    store.work()
    store.submit(SAMPLE | {"recorded": {"A103/1": 2000}})
    store.work()
    with pytest.raises(ValueError, match="Superseded"):
        store.decide(old, "reviewer", 0, "accept", "A103/1", "verified")


def test_late_settlement():
    paid = SAMPLE["events"][3] | {
        "event_id": "new",
        "transaction": "new",
        "kind": "paid",
        "date": "2026-12-10",
    }
    r = reconcile(SAMPLE | {"events": [*SAMPLE["events"], paid]})
    assert any(x["finding"] == "Recovered" for x in r["rows"])
