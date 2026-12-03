#!/usr/bin/env python3
"""Testes do recurso assessoria/recursos/verificacoes_gabinete.py.

Duas famílias:
  1. Paridade: os mesmos exemplos passam pelos scripts do Claude Code (scripts/verificar_minuta_gabinete.py,
     scripts/pedidos.py, scripts/verificar_citacoes.py) e pelo recurso do AssessorIA; os achados têm de
     coincidir. Assim, quem alterar uma regra num lado e esquecer o outro vê o teste falhar.
  2. Comportamento próprio do AssessorIA: conferência de "documento citado = documento lido" (ids_lidos)
     e funções puras da matriz de pedidos.
  3. Pacote: cada habilidade tem cabeçalho válido, recursos existentes e está na tabela do Especialista.

Rodar da raiz do repositório:
    python -m unittest discover -s assessoria/testes -v
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.dirname(os.path.dirname(AQUI))
EX = os.path.join(AQUI, "exemplos")
sys.path.insert(0, os.path.join(RAIZ, "assessoria", "recursos"))

import verificacoes_gabinete as vg  # noqa: E402


def ler(nome):
    with open(os.path.join(EX, nome), encoding="utf-8") as f:
        return f.read()


def ids(nome):
    return [l.strip() for l in ler(nome).splitlines() if l.strip()]


def achados(saida):
    """Linhas [ERRO]/[ALERTA] da saída do script original, com a redação do recurso novo."""
    out = []
    for l in saida.splitlines():
        if l.startswith(("[ERRO]", "[ALERTA]")):
            out.append(l.replace("não existe no mapa dos autos", "não existe no índice dos autos"))
    return sorted(out)


def achados_novos(r):
    return sorted([f"[ERRO] {e}" for e in r["erros"]] + [f"[ALERTA] {a}" for a in r["alertas"]])


class Paridade(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def rodar(self, *args):
        p = subprocess.run([sys.executable, "-I", *args], capture_output=True, text=True, cwd=RAIZ)
        return p.returncode, p.stdout

    def mapa(self, lista):
        caminho = os.path.join(self.tmp, "mapa.json")
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump({"documentos": [{"id": int(i)} for i in lista]}, f)
        return caminho

    def _paridade_gate(self, exemplo, final):
        minuta = os.path.join(EX, exemplo)
        args = [os.path.join(RAIZ, "scripts", "verificar_minuta_gabinete.py"), minuta,
                "--mapa", self.mapa(ids("ids-autos.txt")), "--pedidos", os.path.join(EX, "matriz.json")]
        cod, saida = self.rodar(*(args + (["--final"] if final else [])))
        r = vg.verificar_minuta(ler(exemplo), ids_autos=ids("ids-autos.txt"),
                                matriz=json.loads(ler("matriz.json")), final=final)
        self.assertEqual(achados(saida), achados_novos(r))
        self.assertEqual(cod == 0, r["ok"])
        return r

    def test_gate_sentenca_com_vicios(self):
        r = self._paridade_gate("sentenca-com-vicios.md", final=False)
        self.assertFalse(r["ok"])

    def test_gate_sentenca_com_vicios_final(self):
        self._paridade_gate("sentenca-com-vicios.md", final=True)

    def test_gate_despacho_limpo(self):
        r = vg.verificar_minuta(ler("despacho-limpo.md"), ids_autos=ids("ids-autos.txt"))
        cod, saida = self.rodar(os.path.join(RAIZ, "scripts", "verificar_minuta_gabinete.py"),
                                os.path.join(EX, "despacho-limpo.md"), "--mapa", self.mapa(ids("ids-autos.txt")))
        self.assertEqual(achados(saida), achados_novos(r))
        self.assertTrue(r["ok"], r["relatorio"])

    def test_citacoes(self):
        ws = os.path.join(self.tmp, "7000000-00.2026.8.22.0001")
        os.makedirs(ws)
        shutil.copy(os.path.join(EX, "fonte-139947697.txt"), os.path.join(ws, "processo.txt"))
        cod, saida = self.rodar(os.path.join(RAIZ, "scripts", "verificar_citacoes.py"), ws,
                                "--doc", os.path.join(EX, "sentenca-com-vicios.md"))
        c = vg.verificar_citacoes(ler("sentenca-com-vicios.md"), {"ID 139947697": ler("fonte-139947697.txt")})
        self.assertEqual(cod == 0, c["ok"])
        n_orig = int(re.search(r"-> (\d+) citação", saida).group(1))
        self.assertEqual(n_orig, len(c["conferidas"]) + len(c["erros"]))
        self.assertEqual(c["conferidas"][0][1], "ID 139947697")


class ComportamentoAssessorIA(unittest.TestCase):
    def test_id_citado_e_nao_lido(self):
        r = vg.verificar_minuta(ler("sentenca-com-vicios.md"), ids_autos=ids("ids-autos.txt"),
                                ids_lidos=ids("ids-lidos.txt"))
        nao_lidos = [e for e in r["erros"] if "não foi lido nesta conversa" in e]
        self.assertEqual(len(nao_lidos), 1)
        self.assertIn("ID 126766474", nao_lidos[0])
        # ID inexistente é apontado como inexistente, não como "não lido"
        self.assertTrue(any("ID 999999999 não existe" in e for e in r["erros"]))

    def test_avisos_sem_listas(self):
        r = vg.verificar_minuta(ler("despacho-limpo.md"))
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["avisos"]), 2)

    def test_separador_exclui_comentarios(self):
        r = vg.verificar_minuta(ler("sentenca-com-vicios.md"))
        self.assertFalse(any("troco" in e for e in r["erros"] + r["alertas"]))
        self.assertIn("separador", " ".join(r["avisos"]))

    def test_matriz_funcoes_puras(self):
        m = vg.nova_matriz("7000000-00.2026.8.22.0001")
        m = vg.adicionar(m, "Dano moral", parte="autora", origem="ID 125573615", chaves="dano moral")
        m = vg.adicionar(m, "Gratuidade", tipo="processual", chaves=["gratuidade"])
        self.assertEqual([i["id"] for i in m["itens"]], ["P1", "P2"])
        m2 = vg.marcar(m, "P1", "rejeitado", onde="mérito")
        self.assertEqual(m["itens"][0]["status"], "pendente")  # original intacto
        erros, alertas = vg.verificar_matriz(m2, "Rejeito o pedido de dano moral.", final=True)
        self.assertEqual(len(erros), 1)  # P2 pendente no final
        self.assertIn("listar", dir(vg))
        self.assertIn("P1", vg.listar(m2))
        with self.assertRaises(KeyError):
            vg.marcar(m, "P9", "acolhido")

    def test_extenso(self):
        self.assertEqual(vg.extenso(15), "quinze")
        self.assertEqual(vg.extenso(30), "trinta")
        self.assertEqual(vg.extenso(125), "cento e vinte e cinco")


class Pacote(unittest.TestCase):
    def test_habilidades_validas(self):
        p = subprocess.run([sys.executable, "-I", os.path.join(RAIZ, "assessoria", "montar_pacote.py"),
                            "--verificar"], capture_output=True, text=True, cwd=RAIZ)
        self.assertEqual(p.returncode, 0, p.stdout)


if __name__ == "__main__":
    unittest.main()
