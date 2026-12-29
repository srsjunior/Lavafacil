const $ = s => document.querySelector(s);
const esc = t => String(t ?? "").replace(/[&<>"']/g, c => `&#${c.charCodeAt(0)};`);
const brl = v => v.toLocaleString("pt-BR", {style: "currency", currency: "BRL"});
const dataBR = d => d.split("-").reverse().join("/");
const hoje = () => new Date().toLocaleDateString("en-CA", {timeZone: "America/Sao_Paulo"});
async function api(url, method = "GET", body) {
  $("#msg").textContent = "";
  try {
    const r = await fetch(url, {method, headers: {"Content-Type": "application/json"}, body: body && JSON.stringify(body)});
    const d = await r.json();
    if (!r.ok) throw new Error(d.erro);
    return d;
  } catch (e) { $("#msg").textContent = e.message; throw e; }
}
