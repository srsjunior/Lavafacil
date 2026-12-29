import os, tempfile, unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from app import create_app, agora, db

class Fluxo(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.app = create_app("sqlite:///" + os.path.join(self.tmp.name, "t.db"), "teste")
        self.c = self.app.test_client()
        d = agora().date() + timedelta(1)
        self.dia = (d + timedelta(1) if d.weekday() == 6 else d).isoformat()
    def tearDown(self):
        with self.app.app_context(): db.engine.dispose()
        self.tmp.cleanup()
    def reserva(self, hora="09:00", tel="11999999999"):
        return self.app.test_client().post("/api/agendamentos", json=dict(servico_id=2, data=self.dia, hora=hora,
            nome="Ana", telefone=tel, email="ana@ex.com", placa="ABC1D23", marca="Ford", modelo="Focus", ano=2020))
    def livres(self, s=2):
        return self.c.get(f"/api/horarios?servico={s}&data={self.dia}").json

    def test_duracao_e_cancelamento(self):
        self.assertEqual(self.reserva().status_code, 201)
        for h in ("08:30", "09:00", "09:30"):
            self.assertNotIn(h, self.livres()); self.assertEqual(self.reserva(h).status_code, 409)
        self.assertIn("08:00", self.livres()); self.assertIn("10:00", self.livres())
        self.assertNotIn("17:30", self.livres())
        self.c.post("/api/login", json={"senha": "teste"})
        self.c.patch("/api/admin/agendamentos/1", json={"status": "cancelado"})
        self.assertIn("09:00", self.livres())

    def test_simultaneo(self):
        with ThreadPoolExecutor(8) as p:
            codigos = list(p.map(lambda i: self.reserva(tel=f"1190000000{i}").status_code, range(8)))
        self.assertEqual(sorted(codigos), [201] + [409] * 7)

    def test_painel(self):
        self.assertEqual(self.c.get("/api/admin/clientes").status_code, 401)
        self.reserva(); self.c.post("/api/login", json={"senha": "teste"})
        r = self.c.get("/api/admin/resumo?data=" + self.dia).json
        self.assertEqual((r["total"], r["clientes"], r["faturamento"]), (1, 1, 60))
        for s in ("confirmado", "em_andamento", "concluido"):
            self.assertEqual(self.c.patch("/api/admin/agendamentos/1", json={"status": s}).status_code, 200)
        cli = dict(nome="Bia", telefone="11888888888", email="bia@ex.com")
        i = self.c.post("/api/admin/clientes", json=cli).json["id"]
        self.assertEqual(self.c.post("/api/admin/clientes", json=cli).status_code, 409)
        self.assertEqual(self.c.put(f"/api/admin/clientes/{i}", json=dict(cli, nome="Bia S")).status_code, 200)
        v = dict(placa="XYZ-1234", marca="VW", modelo="Gol", ano=2015)
        j = self.c.post(f"/api/admin/clientes/{i}/veiculos", json=v).json["id"]
        self.assertEqual(self.c.put(f"/api/admin/veiculos/{j}", json=dict(v, ano=2016)).json["ano"], 2016)
        s = dict(nome="Cera", preco="25,50", duracao=30)
        k = self.c.post("/api/admin/servicos", json=s).json["id"]
        self.assertFalse(self.c.put(f"/api/admin/servicos/{k}", json=dict(s, ativo="não")).json["ativo"])
        self.assertEqual(self.c.delete(f"/api/admin/servicos/{k}").status_code, 200)
        self.assertEqual(self.c.delete("/api/admin/servicos/2").status_code, 409)

if __name__ == "__main__": unittest.main()
