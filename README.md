# Dues Ledger

## Review membership instalments and provider events

Membership teams can export dated records from CiviCRM, model collection schedules and distinguish provider retries from additional receipts. Staff review failed collections, pending transfers, refunds, unexpected references and renewals due within 90 days.

![Dues Ledger review workspace](workbench/docs/workspace.png)

[Mobile view](workbench/docs/mobile.png) · [Integration results](workbench/docs/verification.json) · [Example input](workbench/sample.json) · [Workflow tests](workbench/test_flow.py)

## Cross-check the CRM balance

After importing memberships, optionally supply recorded totals as a JSON object keyed by instalment, for example `{"A103/1": 2000}` in GBP pence. Differences surface in the same account view. A newer processed statement with overlapping recorded totals and the same or later statement date blocks stale acceptance for those items. Use one organisation per workspace.

For refunds, supply `against` with the original receipt transaction ID. The ledger validates linked refunds after removing replays, including out-of-order events. It rejects over-refunds and mismatched instalments. Historical unlinked refunds retain their old behaviour. Recovered collections prompt a check for a pending retry. No payment or membership is changed.

## Start locally

Use Python 3.12 on Linux. The API and worker share a local SQLite database. Use a fresh, private workspace for each installation.

```bash
cd workbench
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.lock
python -m pytest -q
export REVIEW_KEY="$(openssl rand -hex 18)"
echo "$REVIEW_KEY"
python app.py sample
python app.py serve
```

Open http://127.0.0.1:8080 and sign in as reviewer with the generated key. Use at least 16 random ASCII characters per key. Set a different VIEW_KEY to enable a read-only viewer. Keep this behind localhost or an SSH tunnel. The roles use shared HTTP Basic credentials. This is a single-team reference deployment without individual identity management.

For Docker, set REVIEW_KEY and run `docker compose up --build` inside workbench. Visit http://127.0.0.1:8814. Compose gives the API and separate worker one persistent volume.

## CiviCRM and payments

1. Copy workbench/extension to the site extensions directory as org.dhia.duesledger. Enable it with `cv ext:enable org.dhia.duesledger`, then `cv flush`.
2. As a trusted administrator run `cv api Duesledger.export limit=100 offset=0 > memberships.json`. Increment offset for further pages. Import one page or combine the values arrays first. Only IDs, dates and membership-type fee assumptions are exported. Verify the current minimum fee and currency against the actual agreement. This cannot infer a historic contracted price.
3. Supply a membership ID, start and end dates, total pence, instalment count and optional combine_first flag. The first two instalments can fall in month two. Month-end dates clamp to the last valid day and spare pennies go to the earliest payments.
4. Import the event array from a provider export. Each instalment reference is membershipID/sequence. Paid and refunded amounts are positive GBP pence. Distinct receipt IDs count separately. Repeated event and transaction IDs are deduplicated. Conflicting identifiers stop processing.
5. The optional read-only `python stripe_import.py > events.json` command accepts a STRIPE_TEST_KEY and PaymentIntents with metadata.instalment. Only test mode GBP records are accepted. The API adapter uses creation dates and does not import refunds. Add refund events separately. No live key or sandbox account was used for verification.

The renewal total assumes each expiring term renews at the entered amount. It is an exposure estimate. The recovery queue requires staff action and never changes access or charges an account.

## Test evidence

A standalone CiviCRM 6.21.2 instance with MariaDB 11 was seeded through API4. The extension was enabled, then the export returned a test membership with a minimum fee of 40. A simulated payment and its replay were reconciled once.

## Review and recovery

Each input becomes a new queued run with a SHA-256 digest. A worker claims the run with an expiring lease and renews it during processing. The database rejects results from stale workers. Temporary failures have a three-attempt budget. Invalid input is retained for diagnosis. SQLite WAL is intended for one host.

The reviewer records a reason for acceptance or hold. Open exceptions and held rows prevent approval. Revision checks reject stale decisions. Reopen an approval to review it again. Replaying a prior input creates a linked run with an independent review history. It does not reverse external transactions. CSV files and domain artifacts are draft exports, accessible before approval. Uploaded inputs remain on local disk until the operator removes the workspace.

## Automation

Open /docs for OpenAPI. Send the X-Workspace header with value 1 on API writes. Use POST /api/jobs for a JSON document, GET /api/jobs/{key} for status and evidence, and POST /api/jobs/{key}/review for decisions. The CLI accepts `python app.py import path.json`, `list`, `show ID` and `worker`.

To use MCP over stdio set the working directory to workbench, use the virtual environment Python executable and arguments `app.py mcp`. The local process inherits access to the workspace. Use only trusted clients. It supports example, history, findings, compare_runs and inspect_data. The last tool executes domain analysis in memory. It never approves a run. The [MCP test](workbench/test_mcp.py) opens a real client session and exercises the tools.

## Deployment boundaries

Run this as a private local service. Expose only the loopback endpoint and use a trusted SSH tunnel for remote access. Do not put shared credentials on a public listener. Keep real identity data, financial records, keys, uploaded media, runtime databases and model weights out of version control. The worker stores original inputs and review notes. Use fictional records for demonstrations. The MCP process reads the same workspace as the API and must be run under a trusted OS account.
