"""Reconcile CiviCRM membership schedules with payment events in GBP pence."""

import datetime as dt, json, calendar, csv
from collections import defaultdict
from pathlib import Path

NAME = "Dues Ledger"
SAMPLE = json.loads(Path(__file__).with_name("sample.json").read_text())


def day(s):
    return dt.date.fromisoformat(s)


def amount(value):
    if type(value) != int or value <= 0:
        raise ValueError("Positive integer pence required")
    return value


def schedule(m):
    start = day(m["start"])
    n = m.get("instalments", 1)
    if type(n) != int or not 1 <= n <= 60:
        raise ValueError("1–60 instalments supported")
    base, extra = divmod(amount(m["pence"]), n)
    if not base:
        raise ValueError("Instalment below one penny")
    for i in range(n):
        year, month = divmod(
            start.month
            - 1
            + i
            + (1 if i == 0 and n > 1 and m.get("combine_first") else 0),
            12,
        )
        due = start.replace(
            year=start.year + year,
            month=month + 1,
            day=min(start.day, calendar.monthrange(start.year + year, month + 1)[1]),
        )
        yield str(m["id"]) + "/" + str(i + 1), due, base + int(i < extra)


def reconcile(data):
    today = day(data["as_of"])
    grace = int(data.get("grace", 5))
    rows = []
    events = defaultdict(list)
    seen = {}
    payments = {}
    linked_refunds = {}
    recorded = data.get("recorded") if data.get("recorded") is not None else {}
    if not isinstance(recorded, dict) or any(
        type(v) is not int or v < 0 for v in recorded.values()
    ):
        raise ValueError(
            "Recorded totals must be nonnegative integer pence by instalment"
        )
    balance = 0
    repeated = 0
    renewals = []
    due_ids = set()
    if grace < 0:
        raise ValueError("Grace period must be nonnegative")
    for event in data["events"]:
        ref = event["event_id"]
        key = event["instalment"]
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError("Missing event ID")
        if event.get("currency", "GBP").upper() != "GBP":
            raise ValueError("Expected GBP")
        amount(event["pence"])
        if event["kind"] not in ("paid", "refund", "failed", "pending"):
            raise ValueError("Unexpected provider state")
        if ref in seen:
            if seen[ref] != event:
                raise ValueError("Conflicting event " + ref)
            repeated += 1
            continue
        seen[ref] = event
        if day(event["date"]) > today:
            raise ValueError("Events after statement date")
        if event["kind"] in ("paid", "refund"):
            payment = (event["kind"], event["transaction"])
            if (
                not isinstance(event["transaction"], str)
                or not event["transaction"].strip()
            ):
                raise ValueError("Missing payment reference")
            if event["kind"] == "refund":
                against = event.get("against")
                if "against" in event and (
                    not isinstance(against, str) or not against.strip()
                ):
                    raise ValueError("Invalid original receipt reference")
                if payment in linked_refunds and linked_refunds[payment] != against:
                    raise ValueError("Conflicting original receipt")
                linked_refunds[payment] = against
            if payment in payments:
                if payments[payment] != [key, event["pence"]]:
                    raise ValueError("Conflicting provider reference")
                repeated += 1
                continue
            payments[payment] = [key, event["pence"]]
        events[key].append(event)
    returned = defaultdict(int)
    for refund, against in linked_refunds.items():
        if against is None:
            continue
        key, value = payments[refund]
        original = payments.get(("paid", against))
        returned[against] += value
        if not original or original[0] != key or returned[against] > original[1]:
            raise ValueError("Refund exceeds or does not match the original receipt")
    for m in data["members"]:
        end = day(m["end"])
        if 0 <= (end - today).days <= 90:
            renewals.append(
                {"membership": m["id"], "end": str(end), "pence": m["pence"]}
            )
        for key, due, expected in schedule(m):
            if key in due_ids:
                raise ValueError("Duplicate membership ID")
            due_ids.add(key)
            ledger = sorted(events.pop(key, []), key=lambda e: e["date"])
            net = sum(
                e["pence"] * {"refund": -1, "paid": 1}.get(e["kind"], 0) for e in ledger
            )
            last = ledger[-1]["kind"] if ledger else None
            days = (today - due).days
            if days >= 0:
                balance += max(0, expected - net)
            state = (
                "Overpayment"
                if net > expected
                else "Settled"
                if net == expected
                else "Review refund"
                if last == "refund"
                else "Await provider"
                if last == "pending"
                else "Upcoming"
                if days < 0
                else "Failed collection"
                if last == "failed"
                else "Grace period"
                if days <= grace
                else "Overdue"
            )
            action = (
                "Verify with provider before contacting member"
                if state == "Failed collection"
                else "Check ledger"
                if state not in ("Settled", "Upcoming")
                else "None"
            )
            difference = net - recorded[key] if key in recorded else None
            if difference:
                action = f"Compare CRM £{recorded[key] / 100:.2f} with provider £{net / 100:.2f} (difference £{difference / 100:+.2f})"
                state = "Ledger difference"
            elif state == "Settled" and any(e["kind"] == "failed" for e in ledger):
                action = "Verify that no collection retry is pending"
                state = "Recovered"
            rows.append(
                dict(
                    id=key,
                    recorded=recorded.get(key),
                    difference=difference,
                    subject="Membership " + key,
                    finding=state,
                    issue=action != "None",
                    evidence=f"{due} · due £{expected / 100:.2f} · net £{net / 100:.2f}",
                    action=action,
                    events=ledger,
                    due=str(due),
                    expected=expected,
                    net=net,
                )
            )
    if set(recorded) - due_ids:
        raise ValueError("Unknown recorded instalment")
    for key, ledger in events.items():
        rows.append(
            dict(
                id=key,
                subject=key,
                issue=True,
                finding="Unknown instalment",
                evidence="Check contribution linkage",
                events=ledger,
            )
        )
    return dict(
        metrics={
            "Outstanding": "£%.2f" % (balance / 100),
            "Replays excluded": repeated,
            "Renewals in 90 days": len(renewals),
            "Renewal value": "£%.2f" % (sum(m["pence"] for m in renewals) / 100),
        },
        rows=rows,
        renewals=renewals,
    )


def process(data, out):
    r = reconcile(data)
    (out / "recovery-review.json").write_text(
        json.dumps([x for x in r["rows"] if x["issue"]], indent=2)
    )
    (out / "renewals.json").write_text(json.dumps(r["renewals"], indent=2))
    return r


def inspect_data(
    members: list[dict],
    events: list[dict],
    as_of: str,
    grace: int = 5,
    recorded: dict | None = None,
) -> dict:
    """Project membership instalments and detect payment discrepancies without changing access."""
    return reconcile(locals())
