// Edge refraction like a thick glass slab (Chrome, Edge, Opera). Other browsers keep the CSS glass.
const NS = "http://www.w3.org/2000/svg";
if (window.chrome) {
  const host = document.body.appendChild(document.createElementNS(NS, "svg"));
  host.style.cssText = "position:absolute;width:0;height:0";
  let next = 0;
  const draw = (el) => {
    const w = el.offsetWidth, h = el.offsetHeight;
    if (!w || h > 900) return (el.style.backdropFilter = "");
    const id = (el.dataset.lens ||= "lens" + next++), r = Math.min(34, h / 2), edge = Math.min(22, h / 4);
    const map = `<svg xmlns="${NS}" width="${w}" height="${h}"><linearGradient id="x"><stop stop-color="#f00"/><stop offset="1" stop-color="#000"/></linearGradient><linearGradient id="y" x2="0" y2="1"><stop stop-color="#00f"/><stop offset="1" stop-color="#000"/></linearGradient><rect width="100%" height="100%" fill="#000"/><rect width="100%" height="100%" rx="${r}" fill="url(#x)"/><rect width="100%" height="100%" rx="${r}" fill="url(#y)" style="mix-blend-mode:difference"/><rect x="${edge}" y="${edge}" width="${w - 2 * edge}" height="${h - 2 * edge}" rx="${r}" fill="#808080" style="filter:blur(${edge / 2}px)"/></svg>`;
    let f = document.getElementById(id);
    if (!f) { f = host.appendChild(document.createElementNS(NS, "filter")); f.id = id; f.setAttribute("color-interpolation-filters", "sRGB"); }
    f.innerHTML = `<feImage x="0" y="0" width="${w}" height="${h}" preserveAspectRatio="none" result="m" href="data:image/svg+xml,${encodeURIComponent(map)}"/><feDisplacementMap in="SourceGraphic" in2="m" scale="70" xChannelSelector="R" yChannelSelector="B"/>`;
    el.style.backdropFilter = `url(#${id}) blur(2px) saturate(1.5)`;
  };
  const size = new ResizeObserver((list) => list.forEach((e) => draw(e.target)));
  const seen = new WeakSet();
  const scan = () => {
    document.querySelectorAll(".glass").forEach((el) => { if (!seen.has(el)) { seen.add(el); size.observe(el); } });
    host.querySelectorAll("filter").forEach((f) => { if (!document.querySelector(`[data-lens="${f.id}"]`)) f.remove(); });
  };
  new MutationObserver(scan).observe(document.getElementById("root"), { childList: true, subtree: true });
}
