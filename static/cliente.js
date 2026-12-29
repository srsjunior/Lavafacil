let servico, hora, dados;
const f = $("#f");
const extenso = d => new Date(d + "T12:00").toLocaleDateString("pt-BR", {weekday: "long", day: "numeric", month: "long", year: "numeric"});
const cartao = (s, acao = "") => `<div class="icone">${s.duracao > 60 ? "🧽" : s.duracao > 30 ? "✨" : "🚗"}</div><div class="info"><h3>${esc(s.nome)}</h3>🕒 ${s.duracao} min<br>${esc(s.descricao)}</div><div class="preco"><strong>${brl(s.preco)}</strong>${acao}</div>`;
function tela(n) {
  ["#inicio", "#f", "#revisao", "#ok"].forEach((id, i) => $(id).hidden = i !== n);
  $("#passos").hidden = n === 0; $("#voltar").hidden = n !== 1 && n !== 2;
  document.querySelectorAll("#passos li").forEach((li, i) => li.className = i < n || n === 3 ? "feito" : i === n ? "atual" : "");
  $("#voltar").onclick = () => tela(n - 1);
  $("#msg").textContent = ""; scrollTo(0, 0);
}
api("/api/servicos").then(ss => ss.forEach(s => {
  const el = document.createElement("div");
  el.className = "card";
  el.innerHTML = cartao(s, `<button class="p">📅 Agendar</button>`);
  el.querySelector("button").onclick = () => {
    servico = s; $("#escolhido").innerHTML = `<div class="card">${cartao(s)}</div>`;
    f.data.min = hoje(); f.data.value ||= hoje(); tela(1); carregar();
  };
  $("#lista").append(el);
}));
async function carregar() {
  hora = null; $("#horas").innerHTML = "";
  if (!f.data.value) return;
  const dia = f.data.value;
  const livres = await api(`/api/horarios?servico=${servico.id}&data=${dia}`);
  if (dia !== f.data.value) return;
  $("#horas").innerHTML = "";
  $("#aviso").textContent = livres.length ? extenso(dia) : "Sem horários nesse dia. Escolha outra data.";
  for (let m = 480; livres.length && m < 1080; m += 30) {
    const h = `${String(m / 60 | 0).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
    const b = document.createElement("button");
    b.type = "button"; b.disabled = !livres.includes(h);
    b.innerHTML = `<b>${h}</b><small>${b.disabled ? "Indisponível" : "Disponível"}</small>`;
    b.onclick = () => { hora = h; document.querySelectorAll(".sel").forEach(x => x.classList.remove("sel")); b.classList.add("sel"); };
    $("#horas").append(b);
  }
}
f.data.onchange = carregar;
f.onsubmit = e => {
  e.preventDefault();
  if (!hora) { $("#msg").textContent = "Escolha um horário."; return; }
  dados = {...Object.fromEntries(new FormData(f)), servico_id: servico.id, hora};
  $("#resumo").innerHTML = [["Serviço", servico.nome], ["Cliente", `${dados.nome}, ${dados.telefone}`], ["E-mail", dados.email],
    ["Veículo", `${dados.marca} ${dados.modelo} ${dados.ano}, ${dados.placa.toUpperCase()}`], ["Data", extenso(dados.data)], ["Horário", hora], ["Total", brl(servico.preco)]]
    .map(([t, v]) => `<div class="linha"><span>${t}</span><b>${esc(v)}</b></div>`).join("");
  tela(2);
};
$("#confirmar").onclick = async e => {
  const botao = e.currentTarget; botao.disabled = true;
  try {
    const r = await api("/api/agendamentos", "POST", dados);
    $("#ok").innerHTML = `<h2>✅ Agendamento nº ${r.id} recebido</h2><p>${esc(r.nome)}, placa ${esc(r.placa)}<br>${esc(r.servico)}, ${brl(r.preco)}<br>${extenso(r.data)} às ${r.hora}</p><a href="/">Fazer outro agendamento</a>`;
    tela(3);
  } catch { const m = $("#msg").textContent; tela(1); await carregar(); $("#msg").textContent = m; }
  finally { botao.disabled = false; }
};
