const $ = (s) => document.querySelector(s);
const money = (n) =>
  new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" }).format(
    n,
  );
const esc = (v) =>
  String(v ?? "").replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const form = $("#entry");
const page = (form || $("#metrics"))?.dataset.page;
let rows = [],
  products = [];
async function api(path, method = "GET", body) {
  const r = await fetch("/api/" + path, {
    method,
    headers: { "Content-Type": "application/json" },
    ...(body ? { body: JSON.stringify(body) } : {}),
  });
  const d = await r.json();
  if (!r.ok) throw Error(d.error || "Request failed");
  return d;
}
function notice(msg, error = false) {
  const n = $("#notice");
  n.hidden = false;
  n.textContent = msg;
  n.className = error ? "error" : "";
}
function badge(s) {
  return `<span class="status ${esc(s.toLowerCase())}">${esc(s)}</span>`;
}
function render() {
  const q = ($("#search")?.value || "").toLowerCase();
  const data = rows.filter((r) =>
    Object.values(r).some((v) => String(v).toLowerCase().includes(q)),
  );
  let heads, body;
  if (page === "products") {
    heads = ["ID", "Product", "Unit price", "Stock", "Availability"];
    body = data.map((r) => [
      r.id,
      esc(r.name),
      money(r.price_cents / 100),
      r.stock,
      badge(r.stock < 10 ? "Low" : "Healthy"),
    ]);
  } else if (page === "customers") {
    heads = ["ID", "Customer", "Email", "Phone"];
    body = data.map((r) => [
      r.id,
      esc(r.name),
      esc(r.email),
      esc(r.phone || "—"),
    ]);
  } else {
    heads = [
      "Order",
      "Customer",
      "Date",
      "Total",
      "Status",
      ...(page === "orders" ? ["Actions"] : []),
    ];
    body = data.map((r) => {
      const next =
        {
          Pending: ["Processing", "Cancelled"],
          Processing: ["Completed", "Cancelled"],
        }[r.status] || [];
      return [
        "#" + r.id,
        esc(r.customer),
        esc(r.created_at) + " UTC",
        money(r.total),
        badge(r.status),
        ...(page === "orders"
          ? [
              next
                .map(
                  (s) =>
                    `<button class="secondary" data-id="${Number(r.id)}" data-status="${s}">${s === "Cancelled" ? "Cancel" : s === "Completed" ? "Complete" : "Process"}</button>`,
                )
                .join("") || "—",
            ]
          : []),
      ];
    });
  }
  $("#table").innerHTML = body.length
    ? `<table><thead><tr>${heads.map((h) => `<th>${h}</th>`).join("")}</tr></thead><tbody>${body.map((r) => `<tr>${r.map((v) => `<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table>`
    : '<div class="empty">No records to display yet.</div>';
}
function options(el, items, label) {
  el.replaceChildren(new Option("Select…", ""));
  items.forEach((r) => el.add(new Option(label(r), r.id)));
}
function estimate() {
  if (page !== "orders") return;
  const p = products.find((r) => r.id === Number(form.product_id.value));
  $("#estimate").textContent = money(
    ((p?.price_cents || 0) / 100) * (Number(form.quantity.value) || 0),
  );
}
async function load() {
  if (page === "dashboard") {
    const d = await api("dashboard");
    $("#metrics").innerHTML = [
      ["Customers", d.customers],
      ["Products", d.products],
      ["Orders", d.orders],
      ["Completed sales", money(d.revenue)],
      ["Low stock", d.low_stock],
    ]
      .map(
        ([k, v]) =>
          `<div class="metric"><span>${k}</span><strong>${v}</strong></div>`,
      )
      .join("");
    rows = (await api("orders")).slice(0, 8);
    renderAnalytics(await api("analytics"));
  } else {
    rows = await api(page);
    if (page === "orders") {
      const [c, p] = await Promise.all([api("customers"), api("products")]);
      products = p;
      options(form.customer_id, c, (r) => r.name);
      options(
        form.product_id,
        p.filter((r) => r.stock > 0),
        (r) => `${r.name} (${r.stock} available)`,
      );
      estimate();
    }
  }
  render();
}
$("#search")?.addEventListener("input", render);
form?.addEventListener("input", estimate);
form?.addEventListener("submit", async (e) => {
  e.preventDefault();
  const b = form.querySelector("button");
  b.disabled = true;
  try {
    const d = Object.fromEntries(new FormData(form));
    for (const k of ["stock", "customer_id", "product_id", "quantity"])
      if (k in d) d[k] = Number(d[k]);
    const r = await api(page, "POST", d);
    form.reset();
    notice(r.message);
    await load();
  } catch (e) {
    notice(e.message, true);
  } finally {
    b.disabled = false;
  }
});
$("#table")?.addEventListener("click", async (e) => {
  const b = e.target.closest("button[data-id]");
  if (!b) return;
  if (
    b.dataset.status === "Cancelled" &&
    !confirm("Cancel this order and restore stock?")
  )
    return;
  b.disabled = true;
  try {
    const r = await api(`orders/${b.dataset.id}/status`, "PATCH", {
      status: b.dataset.status,
    });
    notice(r.message);
    await load();
  } catch (e) {
    notice(e.message, true);
    b.disabled = false;
  }
});
if (page) load().catch((e) => notice(e.message, true));

function renderAnalytics(d) {
  const max = Math.max(1, ...d.trend.map(r => r.total));
  $("#trend").innerHTML = d.trend.length ? d.trend.map(r => `<div class="trend-row"><span>${esc(r.day)}</span><div class="track"><div style="width:${100*r.total/max}%"></div></div><strong>${money(r.total)}</strong></div>`).join("") : '<p class="muted">No completed sales yet.</p>';
  const colors = {Completed:"#0b766e", Pending:"#d9a441", Processing:"#5689c8", Cancelled:"#c87575"};
  const total = d.statuses.reduce((a,r)=>a+r.count,0);
  let start=0;
  const stops=d.statuses.map(r=>{const end=start+100*r.count/total;const stop=`${colors[r.status]} ${start}% ${end}%`;start=end;return stop;});
  $("#distribution").innerHTML = total ? `<div class="donut" role="img" aria-label="Order status distribution" style="background:conic-gradient(${stops.join(",")})"><div><strong>${total}</strong><small>Orders</small></div></div>`+d.statuses.map(r=>`<div class="legend"><span>${badge(r.status)}</span><strong>${r.count}</strong></div>`).join("") : '<p class="muted">No orders yet.</p>';
  $("#watchlist").innerHTML=d.low.length?d.low.map(r=>`<div class="legend"><span>${esc(r.name)}</span><strong>${r.stock} units</strong></div>`).join(""):'<p class="muted">All stock levels healthy.</p>';
}
