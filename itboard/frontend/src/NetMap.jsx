import { useRef, useState } from "react";

const SHAPE = { ISP: "M-16 6a9 9 0 0 1 4-17 12 12 0 0 1 22 3 8 8 0 0 1 3 14z", Firewall: "M-15-11h30v22h-30zM-15-4h30M-15 4h30M-5-11v7M5-4v8M-5 4v7",
  Router: "M-16 0a16 10 0 1 0 32 0a16 10 0 1 0-32 0M-9 0h18M4-4l5 4-5 4M-4-4l-5 4 5 4", Switch: "M-17-7h34v14h-34zM-12 0h3M-5 0h3M2 0h3M9 0h3",
  Server: "M-11-16h22v32h-22zM-11-5h22M-11 6h22M-6-11h4M-6 0h4M-6 11h4", "Access point": "M-12-3a17 17 0 0 1 24 0M-7 3a10 10 0 0 1 14 0M0 10v1" };
const color = (d) => d.condition !== "Working" ? "#ffb020" : d.online ? "#22e39a" : "#ff5468";

export default function NetMap({ all, branches, site, ports, history, api, reload, openRecord, addDevice }) {
  const [zoom, setZoom] = useState(1), [arrange, setArrange] = useState(false), [drag, setDrag] = useState();
  const [id, setId] = useState(), [port, setPort] = useState(), [error, setError] = useState("");
  const moved = useRef(false);
  const list = all.filter((d) => !d.removed && (!site || String(d.branch) === String(site)));
  const post = async (path, body, method = "POST") => {
    const form = new FormData();
    Object.entries(body).forEach(([k, v]) => form.set(k, v ?? ""));
    try { await api(path, { method, body: form }); setError(""); await reload(); return true; }
    catch (e) { setError(e.message); return false; }
  };

  // Each site is its own box; saved positions are relative to it, so new sites never disturb old ones.
  const sites = [...branches, { id: null, name: "Unassigned" }].map((b) => ({ ...b, devices: list.filter((d) => d.branch === b.id) })).filter((s) => s.devices.length);
  const pos = {};
  sites.forEach((s) => {
    const depth = (d, seen = []) => { const up = s.devices.find((x) => x.id === d.connected_to); return up && !seen.includes(up.id) ? 1 + depth(up, [...seen, d.id]) : 0; };
    const used = {};
    s.devices.forEach((d) => {
      const level = depth(d), n = (used[level] = (used[level] ?? -1) + 1);
      pos[d.id] = drag?.id === d.id ? [drag.x, drag.y] : d.pos_x != null ? [d.pos_x, d.pos_y] : [70 + n * 120, 90 + level * 120];
    });
    s.w = Math.max(380, ...s.devices.map((d) => pos[d.id][0] + 70));
    s.h = Math.max(360, ...s.devices.map((d) => pos[d.id][1] + 80));
  });
  const columns = Math.min(3, sites.length || 1);
  let x = 0, y = 0, rowHeight = 0, width = 0;
  sites.forEach((s, i) => {
    if (i && i % columns === 0) { x = 0; y += rowHeight + 24; rowHeight = 0; }
    s.x = x; s.y = y; x += s.w + 24; rowHeight = Math.max(rowHeight, s.h); width = Math.max(width, x);
    s.devices.forEach((d) => (d.at = [s.x + pos[d.id][0], s.y + pos[d.id][1]]));
  });
  const height = y + rowHeight;
  const at = Object.fromEntries(sites.flatMap((s) => s.devices.map((d) => [d.id, d.at])));

  const down = (e, d) => { moved.current = false; if (!arrange) return; e.currentTarget.setPointerCapture(e.pointerId); setDrag({ id: d.id, sx: e.clientX, sy: e.clientY, ox: pos[d.id][0], oy: pos[d.id][1], x: pos[d.id][0], y: pos[d.id][1] }); };
  const move = (e) => {
    if (!drag) return;
    const dx = (e.clientX - drag.sx) / zoom, dy = (e.clientY - drag.sy) / zoom;
    if (Math.abs(dx) + Math.abs(dy) > 4) moved.current = true;
    setDrag({ ...drag, x: Math.round(Math.max(40, drag.ox + dx)), y: Math.round(Math.max(70, drag.oy + dy)) });
  };
  const up = async () => { if (!drag) return; if (moved.current) await post(`devices/${drag.id}/place/`, { x: drag.x, y: drag.y }); setDrag(); };

  const device = all.find((d) => d.id === id);
  const own = ports.filter((p) => p.device === id).sort((a, b) => a.number.localeCompare(b.number, undefined, { numeric: true }));
  const removed = all.filter((d) => d.removed);
  async function savePort(e) {
    e.preventDefault();
    const body = Object.fromEntries(new FormData(e.target));
    if (await post(port.id ? `ports/${port.id}/` : "ports/", { ...body, device: id }, port.id ? "PATCH" : "POST")) setPort();
  }

  return <div>
    <p className="row chips">
      <button className={arrange ? "on" : ""} onClick={() => setArrange(!arrange)}>{arrange ? "Done arranging" : "Arrange (drag)"}</button>
      <button onClick={() => setZoom(Math.min(2, zoom + 0.15))}>Zoom +</button><button onClick={() => setZoom(Math.max(0.4, zoom - 0.15))}>Zoom −</button>
      <button onClick={async () => { for (const d of list) await post(`devices/${d.id}/place/`, { x: "" }); }}>Auto arrange</button>
      <button onClick={addDevice}>Add device</button>
    </p>
    {error && <p role="alert">{error}</p>}
    <div className="scroll map"><svg width={width * zoom} height={height * zoom} viewBox={`0 0 ${width || 1} ${height || 1}`} fill="currentColor" textAnchor="middle">
      {sites.map((s) => <g key={s.id ?? "none"}><rect className="site" x={s.x + 2} y={s.y + 2} width={s.w - 4} height={s.h - 4} rx="30" /><text x={s.x + s.w / 2} y={s.y + 30} fontWeight="600" fontSize="15">{s.name}: {s.devices.filter((d) => d.online).length}/{s.devices.length} active</text></g>)}
      {list.flatMap((d) => [d.connected_to, d.backup_link].map((to, n) => at[to] && at[d.id] && <line key={d.id + "-" + n} className={d.online && !n ? "flow" : ""} x1={at[d.id][0]} y1={at[d.id][1]} x2={at[to][0]} y2={at[to][1]} stroke={color(d)} strokeWidth="2" strokeDasharray={n || !d.online ? "3 7" : ""} />))}
      {list.map((d) => at[d.id] && <g key={d.id} className="node" tabIndex="0" transform={`translate(${at[d.id]})`} style={{ cursor: arrange ? "move" : "pointer", touchAction: arrange ? "none" : "auto" }}
        onPointerDown={(e) => down(e, d)} onPointerMove={move} onPointerUp={up} onClick={() => { if (!moved.current) { setId(d.id); setPort(); } }} onKeyDown={(e) => e.key === "Enter" && setId(d.id)}>
        <rect x="-34" y="-30" width="68" height="60" rx="22" stroke={id === d.id ? color(d) : undefined} /><path d={SHAPE[d.category] || "M-15-11h30v20h-30zM-7 15h14M0 9v6"} fill="none" stroke="currentColor" strokeWidth="1.8" />
        <circle cx="31" cy="-27" r="8" fill={color(d)} /><text y="46" fontSize="12" fontWeight="600">{d.name}</text><text y="60" fontSize="11">{d.ip_address}</text></g>)}
    </svg></div>

    {device && <section className="glass pad detail">
      <header><h2><span style={{ color: color(device) }}>●</span> {device.name} ({device.category})</h2><button onClick={() => setId()}>Close</button></header>
      <dl>{Object.entries(device.text).filter(([k, v]) => v && !["id", "name", "category", "pos_x", "pos_y", "removed", "image"].includes(k)).map(([k, v]) => <div key={k}><dt>{k.replaceAll("_", " ")}</dt><dd>{v}</dd></div>)}</dl>
      <p className="row chips">
        <button onClick={() => openRecord(device)}>Edit record</button>
        <label>Connected to<select value={device.connected_to ?? ""} onChange={(e) => post(`devices/${id}/`, { connected_to: e.target.value }, "PATCH")}><option value="">Not connected</option>{all.filter((d) => d.id !== id && !d.removed).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
        <button onClick={() => window.confirm(`Remove ${device.name} from the map? Its record is kept.`) && post(`devices/${id}/place/`, { removed: true }).then(() => setId())}>Remove from map</button>
      </p>

      <h3>Ports: {own.filter((p) => p.status === "Up").length} up, {own.filter((p) => p.status === "Down").length} down, {own.filter((p) => p.status === "Disabled").length} disabled</h3>
      <div className="ports">{own.map((p) => <button key={p.id} className={p.status} title={`${p.status} ${p.ip || ""} ${p.mac}`} onClick={() => setPort(p)}>{p.number}</button>)}</div>
      <p className="row chips"><button onClick={() => setPort({ status: "Down" })}>Add port</button>{!own.length && [8, 24, 48].map((n) => <button key={n} onClick={() => post(`devices/${id}/make_ports/`, { count: n })}>Create {n} ports</button>)}</p>
      {port && <form className="record" key={port.id || "new"} onSubmit={savePort}>
        {[["number", "Port"], ["vlan", "VLAN"], ["speed", "Speed"], ["mac", "MAC address"], ["ip", "IP address"], ["description", "What is plugged in"]].map(([k, n]) => <label key={k}>{n}<input name={k} defaultValue={port[k] || ""} required={k === "number"} /></label>)}
        <label>Status<select name="status" defaultValue={port.status}><option>Up</option><option>Down</option><option>Disabled</option></select></label>
        <label>Connected device<select name="connected" defaultValue={port.connected ?? ""}><option value="">None</option>{all.filter((d) => d.id !== id).map((d) => <option key={d.id} value={d.id}>{d.name}</option>)}</select></label>
        <button className="on">Save port</button><button type="button" onClick={() => setPort()}>Cancel</button></form>}
      {own.length > 0 && <div className="scroll"><table><thead><tr>{["Port", "Status", "VLAN", "IP", "MAC", "Plugged in"].map((h) => <th key={h}>{h}</th>)}</tr></thead>
        <tbody>{own.filter((p) => p.status === "Up" || p.mac || p.ip || p.description).map((p) => <tr key={p.id} onClick={() => setPort(p)}><td>{p.number}</td><td>{p.status}</td><td>{p.vlan}</td><td>{p.ip}</td><td>{p.mac}</td><td>{p.text.connected} {p.description}</td></tr>)}</tbody></table></div>}
      <h3>Recent changes</h3>{history.filter((h) => h.record.startsWith(`devices #${id} `)).slice(0, 5).map((h) => <p key={h.id}>{h.text.when} · {h.user} · {h.action} {h.changes}</p>)}
    </section>}

    {removed.length > 0 && <p className="row chips">Removed: {removed.map((d) => <button key={d.id} onClick={() => post(`devices/${d.id}/place/`, { removed: false })}>Restore {d.name}</button>)}</p>}
  </div>;
}
