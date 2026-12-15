import { input } from "./inputs.js";
export function fields(root, d, change) {
  input(root, "CiviCRM export", "file", "", (text) => {
    let m = JSON.parse(text);
    d.members = Array.isArray(m) ? m : m.values;
    d.events = [];
    delete d.recorded;
    change();
  });
  input(root, "Recorded totals · optional JSON", "file", "", (text) => {
    d.recorded = JSON.parse(text);
    change();
  });
  input(root, "Payment events", "file", "", (text) => {
    d.events = JSON.parse(text);
    change();
  });
  input(root, "Statement date", "date", d.as_of, (v) => {
    d.as_of = v;
    change();
  });
  input(root, "Grace days", "number", d.grace || 5, (v) => {
    d.grace = v;
    change();
  });
}

export const theme = "dues",
  title = "Membership dues",
  table = "Instalments",
  columns = ["Account", "Status", "Due date", "Amount", "Paid"],
  start = "New statement",
  intro =
    "Choose a membership export and the matching GBP payment events. Confirm the membership fee against the agreement.";
export const meta = {
  icon: "M5 5v22h9a11 11 0 0 0 0-22H5m6 6v10h3a5 5 0 0 0 0-10h-3",
  create: "New statement",
  edit: "Edit schedule",
  search: "Find account",
};
export function metrics(root, j, { el }) {
  el(root, "small", "Outstanding at " + j.source.as_of);
  el(root, "strong", j.result.metrics.Outstanding);
  let r = j.result.rows;
  el(
    root,
    "p",
    r.filter((x) => x.issue).length +
      " need attention · " +
      j.result.metrics["Replays excluded"] +
      " duplicate events excluded",
  );
}
export function stage(root, j, { el, showMoney, button, selectFilter }) {
  let top = el(root, "div", "", "line");
  el(top, "h2", "Renewals");
  button(top, "All accounts", () => selectFilter(""));
  el(root, "strong", j.result.metrics["Renewal value"]);
  el(root, "p", "Terms ending in the next 90 days");
  for (let r of j.result.renewals
    .slice()
    .sort((a, b) => a.end.localeCompare(b.end))) {
    let item = button(
      root,
      "",
      () => selectFilter(String(r.membership)),
      "renew",
    );
    el(
      item,
      "time",
      new Date(r.end + "T00:00:00Z").toLocaleDateString("en-GB", {
        day: "2-digit",
        month: "short",
        timeZone: "UTC",
      }),
    );
    el(item, "b", r.membership);
    el(item, "span", showMoney(r.pence));
  }
}
export const match = (r, id) => r.id.startsWith(id + "/");
export function cells(tr, r, { el, status, showMoney }) {
  el(tr, "td", r.id);
  status(tr, r);
  el(tr, "td", r.due || "—");
  el(tr, "td", showMoney(r.expected));
  el(tr, "td", showMoney(r.net));
}
export function detail(root, r, j, { el, showMoney }) {
  el(root, "small", "Account " + r.id.split("/")[0]);
  el(root, "h2", r.finding);
  if (r.expected) {
    el(root, "strong", showMoney(r.expected - r.net), "balance");
    el(root, "p", "Balance on instalment " + r.id.split("/").at(-1));
  }
}
export function inspect(root, row, j, { el, showMoney }) {
  el(root, "h3", "Payment history");
  for (let e of row.events) {
    let line = el(root, "div", "", "record");
    el(line, "small", e.date + " · " + e.transaction);
    let b = el(line, "div", "", "line");
    el(b, "b", e.kind);
    el(b, "span", showMoney(e.pence));
  }
  if (!row.events.length) el(root, "p", "No provider events.");
  if (row.action && row.action !== "None") el(root, "p", row.action);
}
