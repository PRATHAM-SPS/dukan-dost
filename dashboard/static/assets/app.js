/* Shared helpers for every DukaanDost page. Plain JS, no build step.
   Exposes window.DD = { $, el, toast, getJSON, put, post, HDR, rupees, initials, mountChrome, me, logout } */
(function () {
  const $ = (id) => document.getElementById(id);
  const HDR = { "X-Requested-With": "dashboard" };

  function el(tag, props, ...kids) {
    const e = document.createElement(tag);
    for (const [k, v] of Object.entries(props || {})) {
      if (v == null || v === false) continue;
      if (k === "class") e.className = v; else if (k === "text") e.textContent = v; else e.setAttribute(k, v === true ? "" : v);
    }
    for (const kid of kids.flat()) if (kid != null && kid !== false) e.append(kid.nodeType ? kid : document.createTextNode(kid));
    return e;
  }

  /* ---- toast ---- */
  function toast(msg, isErr) {
    let t = $("ddToast");
    if (!t) { t = el("div", { id: "ddToast", class: "dd-toast", role: "status", "aria-live": "polite" }); document.body.append(t); }
    t.textContent = msg; t.classList.toggle("err", !!isErr); t.classList.add("show");
    clearTimeout(toast.t); toast.t = setTimeout(() => t.classList.remove("show"), 3200);
  }

  /* ---- offline banner ---- */
  function offlineBanner() {
    const b = el("div", { class: "dd-offline", id: "ddOffline", role: "alert", text: "You're offline. Changes will not save until the connection is back." });
    document.body.prepend(b);
    const sync = () => b.classList.toggle("show", !navigator.onLine);
    addEventListener("online", sync); addEventListener("offline", sync); sync();
  }

  /* ---- fetch ---- */
  async function getJSON(url, opts) {
    let r;
    try { r = await fetch(url, opts); }
    catch (e) { throw new Error("Can't reach your shop. Check the connection and try again."); }
    if (r.status === 401 && !url.startsWith("/api/auth/")) {
      location.href = "/login?expired=1&next=" + encodeURIComponent(location.pathname); throw new Error("Please log in again.");
    }
    const d = await r.json().catch(() => ({}));
    if (!r.ok) throw new Error(d.error || d.detail || "Something went wrong. Please try again.");
    return d;
  }
  const send = (method) => (url, body) => getJSON(url, { method, headers: { ...HDR, "Content-Type": "application/json" }, body: JSON.stringify(body || {}) });
  const post = send("POST"), put = send("PUT");

  const rupees = (n) => "₹" + Number(n || 0).toLocaleString("en-IN");
  const initials = (s) => (String(s || "?").trim()[0] || "?").toUpperCase();

  /* ---- current account ---- */
  let _me = null;
  async function me() { if (!_me) _me = await getJSON("/api/auth/me"); return _me; }
  async function logout() {
    try { await post("/api/auth/logout"); } catch (e) { /* ignore */ }
    location.href = "/login";
  }

  /* ---- app chrome: top bar (+ desktop nav) and phone bottom tab bar ---- */
  const NAV = [["counter", "/", "storefront", "Counter"], ["dues", "/dues", "receipt_long", "Dues"], ["orders", "/orders", "local_shipping", "Orders"], ["settings", "/settings", "settings", "Settings"]];
  async function mountChrome(active) {
    offlineBanner();
    const notice = sessionStorage.getItem("dd_notice");
    if (notice) { sessionStorage.removeItem("dd_notice"); setTimeout(() => toast(notice), 400); }
    const top = $("appbar"), tab = $("tabbar");
    let info = { shop: "" , owner: "" };
    try { info = await me(); } catch (e) { /* page guard handles it */ }
    if (top) {
      top.className = "bg-surface border-b border-hairline sticky top-0 z-40 w-full";
      top.replaceChildren(el("div", { class: "max-w-6xl mx-auto flex items-center gap-3 px-margin md:px-margin-desktop py-3" },
        el("a", { href: "/", class: "flex items-center gap-2.5 no-underline" },
          el("div", { class: "w-9 h-9 rounded-xl bg-primary-container text-on-primary flex items-center justify-center font-title-sm text-title-sm", text: "दु" }),
          el("span", { class: "font-title-sm text-title-sm text-ink-900 font-extrabold tracking-tight", text: "DukaanDost" })),
        el("nav", { class: "hidden md:flex gap-1 bg-sunken p-1 rounded-full ml-6", "aria-label": "Pages" },
          NAV.map(([k, href, , label]) => el("a", { href, "aria-current": k === active ? "page" : null,
            class: "px-4 py-1.5 rounded-full font-label-md text-label-md no-underline " + (k === active ? "bg-surface text-ink-900 ambient-card" : "text-ink-600 hover:text-ink-900"), text: label }))),
        el("div", { class: "flex-1" }),
        el("a", { href: "/settings", class: "flex items-center gap-1.5 bg-tea-50 text-primary px-3 py-1.5 rounded-full no-underline max-w-[60%]" },
          el("span", { class: "material-symbols-outlined text-[16px]", text: "storefront" }),
          el("span", { class: "font-label-sm text-label-sm truncate", id: "chromeShop", text: info.shop || "My shop" }))));
    }
    if (tab) {
      tab.className = "md:hidden fixed bottom-0 inset-x-0 z-40 bg-surface/95 backdrop-blur border-t border-hairline px-3 py-1.5 flex";
      tab.setAttribute("aria-label", "Pages");
      tab.replaceChildren(...NAV.map(([k, href, icon, label]) => el("a", { href, "aria-current": k === active ? "page" : null,
        class: "flex-1 flex flex-col items-center gap-0.5 py-1.5 rounded-xl no-underline font-label-sm text-label-sm " + (k === active ? "bg-tea-100 text-primary" : "text-ink-400") },
        el("span", { class: "material-symbols-outlined" + (k === active ? " fill" : ""), text: icon }), label)));
    }
  }
  function setShopName(name) { const c = $("chromeShop"); if (c) c.textContent = name; }

  window.DD = { $, el, toast, getJSON, put, post, HDR, rupees, initials, mountChrome, setShopName, me, logout };
})();
