# 🚗 LavaFácil

Sistema de agendamento e gestão para lava-rápidos.

**Demonstração:** https://srsjunior.pythonanywhere.com (use apenas dados fictícios)

## 🎯 Problema

Muitos lava-rápidos organizam a agenda por WhatsApp, planilhas ou papel. Isso gera troca excessiva de mensagens, conflitos de horário e dificuldade para visualizar o dia.

## ✅ Funcionalidades

**Cliente**
- Escolha do serviço, com preço e duração
- Horários disponíveis calculados pela duração do serviço
- Revisão e confirmação do agendamento

**Painel administrativo**
- Agendamentos do dia, clientes cadastrados e faturamento previsto
- Filtros por data e status
- Gestão de serviços, clientes e veículos

## 🛠️ Tecnologias

Python, Flask, Flask-SQLAlchemy, SQLite, APIs REST, HTML, CSS e JavaScript. Desenvolvido com apoio de IA.

## 📸 Telas

![Página do cliente](docs/cliente.png)
![Agendamento](docs/agendamento.png)
![Confirmação](docs/confirmacao.png)
![Painel](docs/admin.png)

## ▶️ Como executar (Windows PowerShell)

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
$env:ADMIN_SENHA="defina-uma-senha"
python app.py
```

Cliente em `http://127.0.0.1:5000` e painel em `http://127.0.0.1:5000/admin`.

Testes automatizados: `python -m unittest`

## 📌 Regras atuais

Segunda a sábado, das 8h às 18h, um atendimento por vez, com até 60 dias de antecedência.

## 🗺️ Próximos passos

- [ ] Link próprio para cada estabelecimento (SaaS)
- [ ] Horários e capacidade configuráveis no painel
- [ ] "Meus agendamentos"
- [ ] Lembretes e avisos por WhatsApp
- [ ] Limite de tentativas no login
- [ ] Validação com um lava-rápido real
