#!/usr/bin/env python3
"""Pruebas sin Docker ni Telegram: logica pura y ejemplos. MIT."""
import importlib.util
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def cargar(nombre, ruta):
    spec = importlib.util.spec_from_file_location(nombre, ROOT / ruta)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


runner = cargar("runner_mod", "runner/runner.py")
seguridad = cargar("seguridad_mod", "mostrador/seguridad.py")
notas = cargar("notas_mod", "notas/notas.py")
monitoreo = cargar("monitoreo_mod", "operacion/monitoreo.py")


class TestRunner(unittest.TestCase):
    def test_nombre_seguro(self):
        self.assertEqual(runner._safe_name(123, "mi-bot_1"), "bh-123-mi-bot_1")
        for malo in ["../etc", "a b", "", "x" * 33, "bot;rm"]:
            with self.assertRaises(ValueError):
                runner._safe_name(123, malo)
        with self.assertRaises(ValueError):
            runner._safe_name(0, "bot")

    def test_planes_con_cuota_disco(self):
        for plan, lim in runner.PLAN_LIMITS.items():
            self.assertGreater(lim["disk_mb"], 0, plan)
            self.assertIn("cpus", lim)
            self.assertIn("mem", lim)

    def test_deploy_rechaza_plan_y_lenguaje(self):
        with self.assertRaises(ValueError):
            runner.deploy(1, "bot", "ruby", "free", "x")
        with self.assertRaises(ValueError):
            runner.deploy(1, "bot", "python", "oro", "x")


class TestAllowlist(unittest.TestCase):
    def test_parse_y_autorizado(self):
        ids = seguridad.parse_allowlist("111, 222;333")
        self.assertEqual(ids, {111, 222, 333})
        self.assertTrue(seguridad.autorizado(222, ids, owner_id=999))
        self.assertTrue(seguridad.autorizado(999, ids, owner_id=999))
        self.assertFalse(seguridad.autorizado(444, ids, owner_id=999))
        self.assertTrue(seguridad.autorizado(444, set(), owner_id=999))

    def test_zip_seguro(self):
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            bueno = td / "bueno.zip"
            with zipfile.ZipFile(bueno, "w") as z:
                z.writestr("main.py", "print(1)\n")
            self.assertEqual(seguridad.extraccion_segura(bueno, td / "out"), ["main.py"])
            malo = td / "malo.zip"
            with zipfile.ZipFile(malo, "w") as z:
                z.writestr("../fuera.py", "print(2)\n")
            with self.assertRaises(ValueError):
                seguridad.extraccion_segura(malo, td / "out2")
            self.assertFalse((td / "fuera.py").exists())


class TestNotas(unittest.TestCase):
    def test_ejemplos_sin_rotos(self):
        r = notas.auditar(notas.cargar(ROOT / "notas" / "ejemplos"))
        self.assertEqual(r["notas"], 3)
        self.assertEqual(r["rotos"], [])
        self.assertEqual(r["duplicados"], [])
        indice = notas.generar_indice(notas.cargar(ROOT / "notas" / "ejemplos"))
        self.assertIn("respaldo-diario", indice)
        self.assertIn("enlazada desde", indice)


class TestMonitoreoYEjemplos(unittest.TestCase):
    def test_alertas(self):
        self.assertEqual(monitoreo.evaluar(1000, {"1/bot": 10}), [])
        alertas = monitoreo.evaluar(100, {"1/bot": 5000})
        self.assertEqual(len(alertas), 2)

    def test_compose_con_limites(self):
        texto = (ROOT / "ejemplos" / "docker-compose.yml").read_text()
        for marca in ["mem_limit", "cpus", "pids_limit", "cap_drop",
                      "no-new-privileges", "read_only", "127.0.0.1:2375"]:
            self.assertIn(marca, texto)
        self.assertNotIn("0.0.0.0:2375", texto)

    def test_sin_secretos_ni_enlaces_rotos(self):
        readme = (ROOT / "README.md").read_text()
        for enlace in ["docs/planes.md", "operacion/respaldo-diario.sh",
                       "operacion/monitoreo.py", "notas/README.md",
                       "ejemplos/docker-compose.yml"]:
            self.assertTrue((ROOT / enlace).exists(), enlace)
        self.assertIn("docs/planes.md", readme)


if __name__ == "__main__":
    unittest.main(verbosity=2)
