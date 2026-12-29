"""LavaFácil: agendamento e gestão para lava-rápido."""
import os, re, secrets
from datetime import datetime, date, time, timedelta
from functools import wraps
from zoneinfo import ZoneInfo
from flask import Flask, request, jsonify, render_template, session
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import event
from sqlalchemy.exc import IntegrityError
from werkzeug.exceptions import HTTPException

TZ = ZoneInfo("America/Sao_Paulo")
ABRE, FECHA, PASSO, DIAS_MAX, DOMINGO = 8 * 60, 18 * 60, 30, 60, 6
STATUS = {"agendado": ["confirmado", "cancelado"], "confirmado": ["em_andamento", "cancelado"],
          "em_andamento": ["concluido", "cancelado"], "concluido": [], "cancelado": []}
db = SQLAlchemy()

class Servico(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    descricao = db.Column(db.String(300), default="")
    preco_centavos = db.Column(db.Integer, nullable=False)
    duracao = db.Column(db.Integer, nullable=False)
    ativo = db.Column(db.Boolean, default=True)

class Cliente(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(120), nullable=False)
    telefone = db.Column(db.String(20), unique=True, nullable=False)
    email = db.Column(db.String(120), nullable=False)

class Veiculo(db.Model):
    __table_args__ = (db.UniqueConstraint("cliente_id", "placa"),)
    id = db.Column(db.Integer, primary_key=True)
    cliente_id = db.Column(db.ForeignKey("cliente.id"), nullable=False)
    placa = db.Column(db.String(7), nullable=False)
    marca = db.Column(db.String(60), nullable=False)
    modelo = db.Column(db.String(60), nullable=False)
    ano = db.Column(db.Integer, nullable=False)
    cliente = db.relationship(Cliente)

class Agendamento(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    veiculo_id = db.Column(db.ForeignKey("veiculo.id"), nullable=False)
    servico_id = db.Column(db.ForeignKey("servico.id"), nullable=False)
    inicio = db.Column(db.DateTime, nullable=False, index=True)
    fim = db.Column(db.DateTime, nullable=False)
    preco_centavos = db.Column(db.Integer, nullable=False)  # preço no momento da reserva
    status = db.Column(db.String(20), default="agendado")
    veiculo = db.relationship(Veiculo)
    servico = db.relationship(Servico)

def erro(msg, codigo=400):
    e = HTTPException(description=msg); e.code = codigo; raise e

def texto(d, campo, maximo=120):
    v = str(d.get(campo) or "").strip()
    if not v or len(v) > maximo: erro(f"Preencha o campo {campo} (até {maximo} caracteres).")
    return v

def inteiro(d, campo, minimo, maximo):
    try: v = int(d.get(campo))
    except (TypeError, ValueError): erro(f"{campo} deve ser um número inteiro.")
    if not minimo <= v <= maximo: erro(f"{campo} deve estar entre {minimo} e {maximo}.")
    return v

def dados_cliente(d):
    tel = re.sub(r"\D", "", texto(d, "telefone", 20))
    email = texto(d, "email")
    if len(tel) not in (10, 11): erro("Telefone deve ter DDD e número.")
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email): erro("E-mail inválido.")
    return dict(nome=texto(d, "nome"), telefone=tel, email=email)

def dados_veiculo(d):
    placa = re.sub(r"[\s-]", "", texto(d, "placa", 8)).upper()
    if not re.fullmatch(r"[A-Z]{3}\d[A-Z0-9]\d{2}", placa): erro("Placa inválida.")
    return dict(placa=placa, marca=texto(d, "marca", 60), modelo=texto(d, "modelo", 60),
                ano=inteiro(d, "ano", 1900, date.today().year + 1))

def dados_servico(d):
    try: centavos = round(float(str(d.get("preco")).replace(",", ".")) * 100)
    except (ValueError, OverflowError): erro("Preço inválido.")
    if not 0 < centavos <= 10_000_000: erro("Preço inválido.")
    return dict(nome=texto(d, "nome"), descricao=str(d.get("descricao") or "")[:300],
                preco_centavos=centavos, duracao=inteiro(d, "duracao", 10, FECHA - ABRE),
                ativo=str(d.get("ativo", "sim")).lower() not in ("false", "nao", "não", "0"))

def ler_data(s):
    try: return date.fromisoformat(s)
    except (TypeError, ValueError): erro("Data inválida.")

def agora(): return datetime.now(TZ).replace(tzinfo=None)

def horarios(dia, duracao):
    """Inícios livres: dentro do expediente, no futuro e sem sobreposição."""
    hoje = agora().date()
    if dia.weekday() == DOMINGO or not hoje <= dia <= hoje + timedelta(DIAS_MAX): return []
    base = datetime.combine(dia, time())
    ocupados = Agendamento.query.filter(Agendamento.status != "cancelado", Agendamento.inicio >= base,
                                        Agendamento.inicio < base + timedelta(1)).all()
    livres = []
    for m in range(ABRE, FECHA - duracao + 1, PASSO):
        i = base + timedelta(minutes=m); f = i + timedelta(minutes=duracao)
        if i > agora() and not any(i < a.fim and f > a.inicio for a in ocupados):
            livres.append(i.strftime("%H:%M"))
    return livres

def j_servico(s):
    return dict(id=s.id, nome=s.nome, descricao=s.descricao, preco=s.preco_centavos / 100,
                duracao=s.duracao, ativo=s.ativo)
def j_cliente(c): return dict(id=c.id, nome=c.nome, telefone=c.telefone, email=c.email)
def j_veiculo(v):
    return dict(id=v.id, cliente_id=v.cliente_id, placa=v.placa, marca=v.marca, modelo=v.modelo, ano=v.ano)
def j_agenda(a):
    return dict(id=a.id, data=a.inicio.date().isoformat(), inicio=a.inicio.strftime("%H:%M"),
                fim=a.fim.strftime("%H:%M"), status=a.status, proximos=STATUS[a.status],
                preco=a.preco_centavos / 100, servico=a.servico.nome,
                cliente=j_cliente(a.veiculo.cliente), veiculo=j_veiculo(a.veiculo))

def admin(f):
    @wraps(f)
    def w(*a, **k):
        if not session.get("admin"): erro("Faça login.", 401)
        return f(*a, **k)
    return w

def create_app(uri="sqlite:///lavafacil.db", senha=None):
    app = Flask(__name__)
    senha = senha or os.getenv("ADMIN_SENHA")
    if not senha:
        senha = secrets.token_urlsafe(8); print("Senha do painel nesta execução:", senha)
    app.config.update(SQLALCHEMY_DATABASE_URI=uri, SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(),
                      SQLALCHEMY_ENGINE_OPTIONS={"connect_args": {"timeout": 15}},
                      SESSION_COOKIE_SAMESITE="Lax")
    db.init_app(app)
    with app.app_context():
        # BEGIN IMMEDIATE: o SQLite trava a escrita antes da consulta de disponibilidade,
        # então duas reservas simultâneas são processadas uma de cada vez.
        @event.listens_for(db.engine, "connect")
        def conectar(con, _): con.isolation_level = None
        @event.listens_for(db.engine, "begin")
        def iniciar(con): con.exec_driver_sql("BEGIN IMMEDIATE")
        db.create_all()
        if not Servico.query.first():
            for n, d, p, m in [("Lavagem Simples", "Lavagem externa completa", 3500, 30),
                               ("Lavagem Completa", "Lavagem externa + interna", 6000, 60),
                               ("Lavagem + Higienização", "Lavagem completa + higienização interna profunda", 9000, 90)]:
                db.session.add(Servico(nome=n, descricao=d, preco_centavos=p, duracao=m))
            db.session.commit()

    @app.errorhandler(HTTPException)
    def falha(e): return jsonify(erro=e.description), e.code
    def corpo():
        d = request.get_json(silent=True)
        if not isinstance(d, dict): erro("Envie os dados em JSON.")
        return d
    def salvar(obj, dados):
        for k, v in dados.items(): setattr(obj, k, v)
        db.session.add(obj)
        try: db.session.commit()
        except IntegrityError:
            db.session.rollback(); erro("Telefone ou placa já cadastrados.", 409)
        return obj
    def obter(modelo, i): return db.session.get(modelo, i) or erro("Registro não encontrado.", 404)

    @app.get("/")
    def inicio(): return render_template("index.html")
    @app.get("/admin")
    def painel(): return render_template("admin.html")

    @app.get("/api/servicos")
    def servicos():
        q = Servico.query if session.get("admin") and request.args.get("todos") else Servico.query.filter_by(ativo=True)
        return jsonify([j_servico(s) for s in q.order_by(Servico.preco_centavos)])

    @app.get("/api/horarios")
    def livres():
        s = obter(Servico, request.args.get("servico", type=int) or 0)
        return jsonify(horarios(ler_data(request.args.get("data")), s.duracao))

    @app.post("/api/agendamentos")
    def reservar():
        d = corpo()
        s = obter(Servico, inteiro(d, "servico_id", 1, 10**9))
        if not s.ativo: erro("Serviço indisponível.")
        dc, dv, dia, hora = dados_cliente(d), dados_veiculo(d), ler_data(d.get("data")), texto(d, "hora", 5)
        if hora not in horarios(dia, s.duracao): erro("Esse horário não está mais disponível.", 409)
        # Rota pública não altera cadastro existente (só o painel altera).
        c = Cliente.query.filter_by(telefone=dc["telefone"]).first() or Cliente(**dc)
        v = (c.id and Veiculo.query.filter_by(cliente_id=c.id, placa=dv["placa"]).first()) or Veiculo(cliente=c, **dv)
        i = datetime.combine(dia, time.fromisoformat(hora))
        a = Agendamento(veiculo=v, servico=s, inicio=i, fim=i + timedelta(minutes=s.duracao),
                        preco_centavos=s.preco_centavos)
        db.session.add(a); db.session.commit()
        # Devolve só o que foi digitado, sem expor o cadastro salvo.
        return jsonify(id=a.id, servico=s.nome, data=dia.isoformat(), hora=hora,
                       preco=s.preco_centavos / 100, nome=dc["nome"], placa=dv["placa"]), 201

    @app.post("/api/login")
    def login():
        if not secrets.compare_digest(str(corpo().get("senha", "")).encode(), senha.encode()):
            erro("Senha incorreta.", 401)
        session["admin"] = True; return jsonify(ok=True)
    @app.post("/api/logout")
    def logout():
        session.clear(); return jsonify(ok=True)

    @app.get("/api/admin/resumo")
    @admin
    def resumo():
        dia = ler_data(request.args.get("data") or agora().date().isoformat())
        base = datetime.combine(dia, time())
        do_dia = Agendamento.query.filter(Agendamento.inicio >= base, Agendamento.inicio < base + timedelta(1),
                                          Agendamento.status != "cancelado").order_by(Agendamento.inicio).all()
        prox = Agendamento.query.filter(Agendamento.inicio >= agora(), Agendamento.status.in_(["agendado", "confirmado"])
                                        ).order_by(Agendamento.inicio).limit(5)
        grade = []
        for m in range(ABRE, FECHA, PASSO):
            i = base + timedelta(minutes=m)
            a = next((a for a in do_dia if a.inicio <= i < a.fim), None)
            grade.append(dict(hora=i.strftime("%H:%M"), ocupado=a.veiculo.placa if a else None))
        return jsonify(total=len(do_dia), clientes=Cliente.query.count(),
                       faturamento=sum(a.preco_centavos for a in do_dia) / 100,
                       proximos=[j_agenda(a) for a in prox], grade=[] if dia.weekday() == DOMINGO else grade)

    @app.get("/api/admin/agendamentos")
    @admin
    def listar():
        q = Agendamento.query
        if request.args.get("data"):
            base = datetime.combine(ler_data(request.args["data"]), time())
            q = q.filter(Agendamento.inicio >= base, Agendamento.inicio < base + timedelta(1))
        if request.args.get("status"): q = q.filter_by(status=request.args["status"])
        return jsonify([j_agenda(a) for a in q.order_by(Agendamento.inicio)])

    @app.patch("/api/admin/agendamentos/<int:i>")
    @admin
    def mudar_status(i):
        a, novo = obter(Agendamento, i), corpo().get("status")
        if novo not in STATUS[a.status]: erro("Mudança de status não permitida.", 409)
        a.status = novo; db.session.commit(); return jsonify(j_agenda(a))

    @app.post("/api/admin/servicos")
    @app.put("/api/admin/servicos/<int:i>")
    @admin
    def gravar_servico(i=None):
        d = dados_servico(corpo())
        return jsonify(j_servico(salvar(obter(Servico, i) if i else Servico(), d)))

    @app.delete("/api/admin/servicos/<int:i>")
    @admin
    def excluir_servico(i):
        s = obter(Servico, i)
        if Agendamento.query.filter_by(servico_id=i).first():
            erro("Serviço com histórico não pode ser excluído. Marque como inativo.", 409)
        db.session.delete(s); db.session.commit(); return jsonify(ok=True)

    @app.get("/api/admin/clientes")
    @admin
    def clientes():
        vs = Veiculo.query.all()
        return jsonify([dict(j_cliente(c), veiculos=[j_veiculo(v) for v in vs if v.cliente_id == c.id])
                        for c in Cliente.query.order_by(Cliente.nome)])

    @app.post("/api/admin/clientes")
    @app.put("/api/admin/clientes/<int:i>")
    @admin
    def gravar_cliente(i=None):
        d = dados_cliente(corpo())
        return jsonify(j_cliente(salvar(obter(Cliente, i) if i else Cliente(), d)))

    @app.post("/api/admin/clientes/<int:c>/veiculos")
    @app.put("/api/admin/veiculos/<int:i>")
    @admin
    def gravar_veiculo(c=None, i=None):
        d = dados_veiculo(corpo())
        v = obter(Veiculo, i) if i else Veiculo(cliente_id=obter(Cliente, c).id)
        return jsonify(j_veiculo(salvar(v, d)))
    return app

if __name__ == "__main__":
    create_app().run(host="127.0.0.1", port=5000, threaded=True)
