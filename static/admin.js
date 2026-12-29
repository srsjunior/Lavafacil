let aba = "resumo";
const tela = $("#tela"), A = "/api/admin/";
const nomes = {confirmado: "Confirmar", em_andamento: "Iniciar", concluido: "Concluir", cancelado: "Cancelar"};
function item(html, botoes = []) {
  const d = document.createElement("div"); d.className = "card"; d.innerHTML = `<div>${html}</div><div></div>`;
  botoes.forEach(([t, fn]) => { const b = document.createElement("button"); b.textContent = t; b.onclick = fn; d.lastChild.append(b); });
  tela.append(d);
}
function formulario(titulo, campos, v, url, metodo) {
  const f = $("#dlg form");
  f.innerHTML = `<h2>${titulo}</h2>` + campos.map(c => `<label>${c}<input name="${c}" value="${esc(v[c])}"></label>`).join("") +
    `<p id="erro"></p><button class="p">Salvar</button> <button type="button" onclick="dlg.close()">Fechar</button>`;
  f.onsubmit = async e => {
    e.preventDefault();
    try { await api(url, metodo, Object.fromEntries(new FormData(f))); $("#dlg").close(); mostrar(); }
    catch (x) { f.querySelector("#erro").textContent = x.message; }
  };
  $("#dlg").showModal();
}
const agenda = a => item(`<b>${dataBR(a.data)} ${a.inicio} às ${a.fim}</b> (${a.status})<br>${esc(a.servico)}, ${brl(a.preco)}<br>${esc(a.cliente.nome)}, ${esc(a.cliente.telefone)}, ${esc(a.cliente.email)}<br>${esc(a.veiculo.marca)} ${esc(a.veiculo.modelo)} ${a.veiculo.ano}, ${a.veiculo.placa}`,
  a.proximos.map(s => [nomes[s], async () => { if (s !== "cancelado" || confirm("Cancelar este agendamento?")) { await api(A + "agendamentos/" + a.id, "PATCH", {status: s}); mostrar(); } }]));
const S = ["nome", "descricao", "preco", "duracao", "ativo"], C = ["nome", "telefone", "email"], V = ["placa", "marca", "modelo", "ano"];
let pedido = 0;
async function mostrar() {
  const n = ++pedido, data = $("#data").value;
  $("#filtros").hidden = !["resumo", "agenda"].includes(aba); $("#lst").hidden = aba !== "agenda";
  const url = {resumo: `${A}resumo?data=${data}`, agenda: `${A}agendamentos?data=${data}&status=${$("#status").value}`,
    servicos: "/api/servicos?todos=1", clientes: A + "clientes"}[aba];
  const d = await api(url);
  if (n !== pedido) return;
  tela.innerHTML = "";
  if (aba === "resumo") {
    item(`<span class="num">${d.total}</span> agendamentos no dia<br><span class="num">${d.clientes}</span> clientes<br><span class="num">${brl(d.faturamento)}</span> previstos no dia`);
    tela.insertAdjacentHTML("beforeend", `<section><h2>Horários do dia</h2><div class="grade">${d.grade.map(g => `<div class="${g.ocupado ? "oc" : "livre"}">${g.hora}<br>${g.ocupado || "livre"}</div>`).join("") || "Fechado"}</div></section><h2>Próximos agendamentos</h2>`);
    d.proximos.forEach(agenda);
  } else if (aba === "agenda") {
    d.forEach(agenda); if (!d.length) item("Nenhum agendamento com esses filtros.");
  } else if (aba === "servicos") {
    item("Serviços", [["Novo serviço", () => formulario("Novo serviço", S, {ativo: "sim"}, A + "servicos", "POST")]]);
    d.forEach(s => item(`<b>${esc(s.nome)}</b><br>${brl(s.preco)}, ${s.duracao} min, ${s.ativo ? "ativo" : "inativo"}`, [
      ["Editar", () => formulario("Editar serviço", S, {...s, ativo: s.ativo ? "sim" : "não"}, A + "servicos/" + s.id, "PUT")],
      ["Excluir", async () => { if (confirm("Excluir serviço?")) { await api(A + "servicos/" + s.id, "DELETE"); mostrar(); } }]]));
  } else {
    item("Clientes", [["Novo cliente", () => formulario("Novo cliente", C, {}, A + "clientes", "POST")]]);
    d.forEach(c => item(`<b>${esc(c.nome)}</b><br>${esc(c.telefone)}, ${esc(c.email)}`, [
      ["Editar", () => formulario("Editar cliente", C, c, A + "clientes/" + c.id, "PUT")],
      ["Novo veículo", () => formulario("Novo veículo", V, {}, `${A}clientes/${c.id}/veiculos`, "POST")],
      ...c.veiculos.map(v => [v.placa, () => formulario("Editar veículo", V, v, A + "veiculos/" + v.id, "PUT")])]));
  }
}
const entrar = () => { $("#login").hidden = true; $("#app").hidden = false; mostrar(); };
$("#login").onsubmit = async e => { e.preventDefault(); await api("/api/login", "POST", {senha: e.target.senha.value}); e.target.reset(); entrar(); };
document.querySelectorAll("[data-t]").forEach(b => b.onclick = () => { aba = b.dataset.t; if (aba === "agenda") $("#data").value = ""; else if (!$("#data").value) $("#data").value = hoje(); mostrar(); });
$("#data").value = hoje(); $("#data").onchange = $("#status").onchange = mostrar;
$("#sair").onclick = async () => { await api("/api/logout", "POST"); location.reload(); };
