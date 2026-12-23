import { useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import "./glass.css";
import "./lens.js";
import NetMap from "./NetMap.jsx";

async function api(path, options = {}) {
  const token = document.cookie.match(/csrftoken=([^;]+)/)?.[1];
  const r = await fetch(`/api/${path}`, { ...options, headers: { "X-CSRFToken": token } });
  if (r.status === 403 && !options.method) location.href = "/api-auth/login/?next=/";
  if (!r.ok) throw new Error(await r.text());
  return r.json();
}
const NAMES = { ports: "Switch ports", reports: "Reports", purchases: "Purchase requests", stocks: "Stock levels", stocktxns: "Stock in / out", dashboard: "Dashboard", items: "Inventory", devices: "Network devices", movements: "Stock out and transfers", repairs: "Repairs", incidents: "Helpdesk tickets", people: "Users", software: "Software", databases: "Databases", vendors: "Vendors", branches: "Branches", documents: "Documents", history: "Change history" };
const ICON = { ISP: "☁️", Router: "🔀", Firewall: "🧱", Switch: "🔌", Server: "🗄️", "Access point": "📶", "CCTV camera": "📷", NVR: "📼", DVR: "📼" };

function Bars({ title, rows }) {
  const top = Math.max(1, ...rows.map((r) => r[1]));
  return <section className="glass pad"><h2>{title}</h2>{!rows.length && <p>No data yet.</p>}{rows.map(([k, n]) => <div className="bar" key={k}><span>{k || "Not set"}</span><i style={{ width: `${(n / top) * 100}%` }} /><b>{n.toLocaleString()}</b></div>)}</section>;
}
const ICONS = { ports: "🔌", dashboard: "⌂", reports: "▤", purchases: "🛒", items: "💻", stocks: "📦", stocktxns: "⇅", movements: "⇄", incidents: "🎫", repairs: "🔧", devices: "🖧", software: "💿", databases: "🗄", people: "👤", branches: "🏢", vendors: "🤝", documents: "📄", history: "🕘" };

const GROUPS = { Overview: ["dashboard", "reports"], Procurement: ["purchases"], "Assets and store": ["items", "stocks", "stocktxns", "movements"], Support: ["incidents", "repairs"],
  Infrastructure: ["devices", "ports", "software", "databases"], Organisation: ["people", "branches", "vendors"], Records: ["documents", "history"] };

function App() {
  const [page, setPage] = useState("dashboard"), [meta, setMeta] = useState(), [data, setData] = useState({});
  const [edit, setEdit] = useState(), [msg, setMsg] = useState(""), [q, setQ] = useState(""), [hits, setHits] = useState(), [picked, setPicked] = useState();
  const [cat, setCat] = useState(""), [life, setLife] = useState(), [formCat, setFormCat] = useState(""), [infraBranch, setInfraBranch] = useState("");
  const load = async () => {
    const info = await api("meta/");
    const keys = [...Object.keys(info.models), "history"];
    const lists = await Promise.all(keys.map((k) => api(k + "/")));
    setData(Object.fromEntries(keys.map((k, i) => [k, lists[i]]))); setMeta(info);
  };
  useEffect(() => { load().catch((e) => setMsg(e.message)); }, []);
  const [theme, setTheme] = useState(() => { try { return localStorage.theme || "dark"; } catch { return "dark"; } });
  useEffect(() => { document.documentElement.dataset.theme = theme; try { localStorage.theme = theme; } catch {} }, [theme]);
  useEffect(() => { const t = setInterval(() => page === "dashboard" && load().catch(() => {}), 30000); return () => clearInterval(t); }, [page]);
  useEffect(() => { const tag = new URLSearchParams(location.search).get("asset"); if (tag) { setQ(tag); api("search/?q=" + encodeURIComponent(tag)).then(setHits); } }, []);
  if (!meta) return <p className="glass pad">{msg || "Loading"}</p>;
  const open = (record) => { setEdit(record); setFormCat(record?.category || cat); };
  const go = (p, record) => { setLife(); setPage(p); setCat(""); setFormCat(record?.category || ""); setEdit(record); setHits(); setMsg(""); };
  const label = (o) => o.tag ? `${o.tag} ${o.category}` : o.name || o.title || `#${o.id}`;
  const fields = meta.models[page] || ["when","user","action","record","changes"].map((n) => ({ name: n, label: n }));

  async function save(e) {
    e.preventDefault();
    const form = new FormData(e.target);
    for (const f of fields) {
      if (f.type === "specs") {
        const specs = { ...edit.specs };
        for (const k of meta.specs[form.get("category")] || []) { specs[k] = form.get("spec:" + k); form.delete("spec:" + k); }
        form.set("specs", JSON.stringify(specs));
      }
      if (f.locked) continue;
      if (f.type === "bool") form.set(f.name, form.has(f.name) ? "true" : "false");
      if (f.type === "file" && !form.get(f.name)?.size) form.delete(f.name);
      if (f.type === "datetime-local" && form.get(f.name)) form.set(f.name, new Date(form.get(f.name)).toISOString());
    }
    try { await api(`${page}/${edit.id ? edit.id + "/" : ""}`, { method: edit.id ? "PATCH" : "POST", body: form }); setEdit(); setMsg("Saved"); load(); }
    catch (err) { setMsg("Not saved: " + err.message); }
  }
  async function confirm(id) {
    try { const result = await api(`repairs/${id}/confirm/`, { method: "POST" }); setMsg(`Receipt confirmed by ${result.received_by || "the current user"}`); load(); }
    catch (err) { setMsg(err.message); }
  }
  const input = (f) => {
    const v = edit[f.name] ?? "", p = { name: f.name, required: f.required && !(f.type === "file" && edit.id) };
    if (f.locked) return null;
    if (f.type === "specs") return (meta.specs[formCat] || []).map((k) => <label key={formCat + k}>{k}<input name={"spec:" + k} defaultValue={edit.specs?.[k] || ""} /></label>);
    if (f.name === "category" && f.type === "select") return <label key={f.name}>{f.label}<select name="category" required value={formCat} onChange={(e) => setFormCat(e.target.value)}><option value="">Choose</option>{f.choices.map((c) => <option key={c}>{c}</option>)}</select></label>;
    if (f.name === "image") return <label key={f.name}>Image<input type="file" name="image" accept="image/*" /></label>;
    let box;
    if (f.type === "fk" || f.type === "select") box = <select {...p} defaultValue={v}><option value="">Choose</option>
      {f.type === "select" ? f.choices.map((c) => <option key={c}>{c}</option>) : (f.rel === "users" ? meta.users : data[f.rel]).map((o) => <option key={o.id} value={o.id}>{label(o)}</option>)}</select>;
    else if (f.type === "bool") box = <input type="checkbox" name={f.name} defaultChecked={!!v} />;
    else if (f.type === "textarea") box = <textarea {...p} defaultValue={v} />;
    else if (f.type === "file") box = <input {...p} type="file" />;
    else box = <input {...p} type={f.type} step="any" defaultValue={f.type === "datetime-local" && v ? new Date(new Date(v) - new Date(v).getTimezoneOffset() * 6e4).toISOString().slice(0, 16) : v ?? (f.name === "quantity" ? 1 : "")} />;
    return <label key={f.name}>{f.label}{box}</label>;
  };
  const cell = (row, f) => {
    const v = row.text ? row.text[f.name] : row[f.name];
    if (f.name === "image" && v) return <a href={`/api/file/${v}`}><img src={`/api/file/${v}`} alt="" width="56" /></a>;
    return f.type === "file" && v ? <a href={`/api/file/${v}`}>Download</a> : v;
  };
  const hasCat = page === "items" || page === "devices";
  const rows = (data[page] || []).filter((r) => !cat || r.category === cat).filter((r) => page !== "devices" || !infraBranch || String(r.branch) === String(infraBranch));
  const cols = fields.filter((f) => f.type !== "specs" && rows.some((r) => ![null, "", undefined].includes(r[f.name])));
  const specCols = hasCat && cat ? meta.specs[cat] || [] : [];
  const count = (list, key) => Object.entries(list.reduce((a, i) => ({ ...a, [i[key]]: (a[i[key]] || 0) + (i.quantity || 1) }), {}));
  const devices = data.devices.filter((d) => !d.removed);
  const infraDevices = devices.filter((d) => !infraBranch || String(d.branch) === String(infraBranch));
  const items = data.items || [];
  const soon = items.filter((i) => i.warranty_until && (new Date(i.warranty_until) - Date.now()) / 864e5 >= 0 && (new Date(i.warranty_until) - Date.now()) / 864e5 <= 90);
  const low = data.stocks.filter((x) => x.balance <= x.minimum);
  const cards = [["IT assets", items.length, "items"], ["In use", items.filter((i) => i.status === "In use").length, "items"], ["In store", items.filter((i) => i.status === "In store").length, "items"],
    ["Under repair", items.filter((i) => i.status === "Under repair").length, "repairs"], ["Open tickets", data.incidents.filter((i) => i.status !== "Resolved").length, "incidents"],
    ["Warranty ends in 90 days", soon.length, "items"], ["Low stock", low.length, "stocks"]];
  return <div className="shell">
    <nav className="glass">{Object.entries(GROUPS).map(([g, keys]) => <div key={g} className="group"><small>{g}</small>{keys.map((k) => <button key={k} className={k === page ? "on" : ""} onClick={() => go(k)}><span className="ico">{ICONS[k]}</span>{NAMES[k]}</button>)}</div>)}<button onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>{theme === "dark" ? "Light theme" : "Dark theme"}</button><form method="post" action="/api-auth/logout/?next=/"><input type="hidden" name="csrfmiddlewaretoken" value={document.cookie.match(/csrftoken=([^;]+)/)?.[1] || ""} /><button>Sign out ({meta.me.name}{meta.me.branch && `, ${meta.me.branch}`})</button></form></nav>
    <main>
      <form className="glass search" onSubmit={async (e) => { e.preventDefault(); setHits(await api("search/?q=" + encodeURIComponent(q))); }}>
        <input value={q} onChange={(e) => setQ(e.target.value)} placeholder="Search name, asset ID, serial, IP, date (2026-12-23)" aria-label="Search everything" /><button>Search</button>
      </form>
      {msg && <p role="status" className="glass pad">{msg}</p>}
      {hits ? <section className="glass pad"><h2>{hits.length} results</h2>{hits.map((h) => <p key={h.type + h.id}><button onClick={() => go(h.type, h.type === "history" || h.type === "movements" ? undefined : data[h.type].find((r) => r.id === h.id))}>{NAMES[h.type]}</button> {h.summary}</p>)}</section>
      : page === "reports" ? <div className="two">
          <Bars title="Purchase value by month" rows={Object.entries(data.items.reduce((a, i) => i.purchase_date ? { ...a, [i.purchase_date.slice(0, 7)]: (a[i.purchase_date.slice(0, 7)] || 0) + Number(i.price || 0) } : a, {})).sort()} />
          <Bars title="Repair cost by branch" rows={data.branches.map((b) => [b.name, data.repairs.filter((r) => r.branch === b.id).reduce((n, r) => n + Number(r.actual_cost || r.estimated_cost || 0), 0)])} />
          <Bars title="Most repaired assets" rows={data.items.filter((i) => i.repairs).sort((a, b) => b.repairs - a.repairs).slice(0, 10).map((i) => [i.tag, i.repairs])} />
          <Bars title="Tickets by status" rows={count(data.incidents.map((i) => ({ ...i, quantity: 1 })), "status")} />
          <Bars title="Purchase requests by status" rows={count(data.purchases.map((i) => ({ ...i, quantity: 1 })), "status")} />
          <section className="glass pad"><h2>Full reports</h2>{["items","repairs","movements","stocktxns","purchases","devices","incidents"].map((k) => <p key={k} className="row"><span>{NAMES[k]}</span><span><a href={`/api/export/${k}/?fmt=xlsx`}>Excel</a> · <a href={`/api/export/${k}/?fmt=docx`}>Word</a></span></p>)}</section>
        </div>
      : page === "dashboard" ? <>
          <h2>IT Command Center</h2>
          <div className="two">
            <section className="glass pad health"><div className="donut" style={{ "--p": `${devices.length ? (devices.filter((d) => d.online && d.condition === "Working").length / devices.length) * 100 : 0}%` }}><b>{devices.filter((d) => d.online && d.condition === "Working").length}/{devices.length}</b></div><p>Devices healthy</p></section>
            <section className="glass pad problems"><h2>Active problems</h2>{[...devices.filter((d) => !d.online || d.condition !== "Working").map((d) => ["devices", d, `${d.name}: ${d.condition !== "Working" ? d.condition : "inactive"}`]), ...data.incidents.filter((i) => i.status !== "Resolved").map((i) => ["incidents", i, `${i.priority}: ${i.title}`])].map(([p, r, t]) => <button key={p + r.id} onClick={() => go(p, r)}>{t}</button>)}</section>
          </div>
          <div className="two">{cards.map(([n, v, to]) => <button key={n} className="glass card" onClick={() => go(to)}><b>{v}</b>{n}</button>)}</div>
          {(soon.length > 0 || low.length > 0) && <section className="glass pad"><h2>Needs attention</h2>
            {soon.map((i) => <p key={i.id}>{i.tag} {i.category}: warranty ends {i.warranty_until}</p>)}
            {low.map((x) => <p key={"s" + x.id}>{x.name}: {x.balance} {x.unit} left</p>)}</section>}
          <section className="glass pad totals">{[["Network devices", infraDevices.length], ["Active", infraDevices.filter((d) => d.online).length], ["Inactive", infraDevices.filter((d) => !d.online).length], ["Broken", infraDevices.filter((d) => d.condition !== "Working").length]].map(([n, v]) => <div key={n}><b>{v}</b>{n}</div>)}</section>
          <section className="glass pad"><header><h2>Infrastructure</h2><button className="on" onClick={() => go("devices", infraBranch ? { branch: Number(infraBranch) } : {})}>Add device</button></header>
            <p className="row chips"><button className={!infraBranch ? "on" : ""} onClick={() => { setInfraBranch(""); setPicked(); }}>All branches</button>{(data.branches || []).map((b) => <button key={b.id} className={String(infraBranch) === String(b.id) ? "on" : ""} onClick={() => { setInfraBranch(String(b.id)); setPicked(); }}>{b.name}</button>)}</p>
            <NetMap all={data.devices} branches={data.branches} site={infraBranch} ports={data.ports} history={data.history} api={api} reload={load} openRecord={(d) => go("devices", d)} addDevice={() => go("devices", infraBranch ? { branch: Number(infraBranch) } : {})} />
          </section>
          <div className="two">{[["Devices by category", count(infraDevices, "category")], ["Inventory by category", count(data.items, "category")], ["Inventory by status", count(data.items, "status")]].map(([t, list]) => <section key={t} className="glass pad"><h2>{t}</h2>{list.map(([k, n]) => <p key={k} className="row"><span>{k}</span><b>{n}</b></p>)}</section>)}</div>
        </>
      : <section className="glass pad"><header><h2>{NAMES[page]}</h2><span>
            {page !== "history" && <button className="on" onClick={() => open(page === "devices" && infraBranch ? { branch: Number(infraBranch) } : {})}>Add new</button>} {["xlsx","docx","txt","csv"].map((t) => <a key={t} className="btn" href={`/api/export/${page}/?fmt=${t}&category=${encodeURIComponent(cat)}`}>{t === "xlsx" ? "Excel" : t === "docx" ? "Word" : t.toUpperCase()}</a>)} <button onClick={() => print()}>PDF / Print</button></span></header>
          {page === "devices" && <p className="row chips"><button className={!infraBranch ? "on" : ""} onClick={() => { setInfraBranch(""); setEdit(); }}>All branches</button>{(data.branches || []).map((b) => <button key={b.id} className={String(infraBranch) === String(b.id) ? "on" : ""} onClick={() => { setInfraBranch(String(b.id)); setEdit(); }}>{b.name}</button>)}</p>}
          {hasCat && <p className="row chips">{["", ...new Set(data[page].map((r) => r.category))].map((c) => <button key={c} className={c === cat ? "on" : ""} onClick={() => { setCat(c); setEdit(); }}>{c || "All categories"}</button>)}</p>}
          {life && <div className="glass pad"><header><h2>History of {life.tag}</h2><button onClick={() => setLife()}>Close</button></header>
            {Object.entries(life.parts).map(([n, list]) => <div key={n}><h3>{n} ({list.length})</h3>{list.map((x, i) => <p key={i}>{Object.entries(x).filter(([k, v]) => v && k !== "id").map(([k, v]) => `${k.replaceAll("_", " ")}: ${v}`).join(" · ")}</p>)}</div>)}</div>}
          {edit && <form className="record" key={page + edit.id} onSubmit={save}>{fields.map(input)}<button className="on">Save</button><button type="button" onClick={() => setEdit()}>Cancel</button></form>}
          <div className="scroll"><table><thead><tr>{cols.map((f) => <th key={f.name}>{f.label}</th>)}{specCols.map((k) => <th key={k}>{k}</th>)}{page === "items" && <th>Times repaired</th>}{page === "stocks" && <th>Balance</th>}<th /></tr></thead>
            <tbody>{rows.map((r) => <tr key={r.id}>{cols.map((f) => <td key={f.name}>{cell(r, f)}</td>)}{specCols.map((k) => <td key={k}>{r.specs?.[k]}</td>)}{page === "items" && <td>{r.repairs}</td>}{page === "stocks" && <td>{r.balance}</td>}<td>
              {!["history","movements","stocktxns"].includes(page) && <button onClick={() => open(r)}>Edit</button>}
              {page === "items" && <a className="btn" href={`/api/items/${r.id}/qr/`} target="_blank" rel="noreferrer">QR</a>}
              {page === "purchases" && (r.status === "Pending" ? (meta.me.approver ? ["Approved", "Rejected"] : []) : r.status === "Approved" ? ["Received"] : []).map((to) => <button key={to} onClick={async () => {
                const form = new FormData(); form.set("to", to); form.set("note", to === "Received" ? "" : prompt("Decision note") || "");
                try { await api(`purchases/${r.id}/step/`, { method: "POST", body: form }); setMsg(to); load(); } catch (e) { setMsg(e.message); } }}>{to === "Approved" ? "Approve" : to === "Rejected" ? "Reject" : "Mark received"}</button>)}
              {page === "items" && <button onClick={async () => setLife({ tag: r.tag, parts: await api(`items/${r.id}/timeline/`) })}>History</button>}
              {page === "repairs" && !r.received_at && <button onClick={() => confirm(r.id)}>Confirm receipt</button>}</td></tr>)}</tbody></table></div>
        </section>}
    </main></div>;
}
createRoot(document.getElementById("root")).render(<App />);
