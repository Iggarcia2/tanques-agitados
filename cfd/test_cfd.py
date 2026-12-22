"""Pruebas de la simulación que no necesitan OpenFOAM. Uso: python3 -m unittest discover -s cfd"""
import json
import subprocess
import tempfile
import unittest
import urllib.parse
from pathlib import Path

import caso
import pedido

RAIZ = Path(__file__).resolve().parent.parent
JS = """
const M = require(process.argv[1]).loadCore();
const casos = {};
function mk(n, f) { const c = M.defaultConfig(); if (f) f(c); casos[n] = { cfg: c, no: M.cfdSupport(c), url: M.cfdRequest(c, 'normal', 'Prueba ``` $(x)') }; }
function tipo(t) { return c => Object.assign(c.imp, M.impDefaults(t, 0.667, 2, 2), { type: t, D: 0.667 }); }
mk('ejemplo'); mk('rushton', tipo('rushton')); mk('paleta', tipo('paddle')); mk('sin_bafles', c => c.baffles.on = false);
mk('dos', c => { c.imp.nImp = 2; c.imp.spacing = 0.8; });
mk('rect', c => c.tank.shape = 'rect'); mk('conico', c => c.tank.bottom = 'cone'); mk('semiesferico', c => c.tank.bottom = 'hemi'); mk('tori', c => c.tank.bottom = 'tori');
mk('rect_largo', c => Object.assign(c.tank, { shape: 'rect', L: 6, W: 1.2 })); mk('toca_fondo', c => { c.tank.bottom = 'hemi'; c.imp.C = 0.13; }); mk('cono_agudo', c => Object.assign(c.tank, { bottom: 'cone', coneAngle: 80 }));
mk('helice', tipo('marine'));
mk('choca', c => c.imp.D = 1.58); mk('fuera', c => c.imp.C = 1.99); mk('rapido', c => c.imp.rpm = 5000); mk('viscoso', c => c.fluid.mu = 500);
console.log(JSON.stringify(casos));
"""


class Simulacion(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        r = subprocess.run(["node", "-e", JS, str(RAIZ / "tests/dump_engine.js")], capture_output=True, text=True, check=True)
        cls.casos = json.loads(r.stdout)

    def test_la_app_y_python_admiten_lo_mismo(self):
        for nombre, c in self.casos.items():
            try:
                caso.leer(c["cfg"])
                ok = True
            except caso.NoSoportado:
                ok = False
            self.assertEqual(ok, not c["no"], f"{nombre}: {c['no']}")
        self.assertEqual({n for n, c in self.casos.items() if not c["no"]}, {"ejemplo", "rushton", "paleta", "sin_bafles", "dos", "rect", "conico", "semiesferico", "tori"})

    def test_el_fondo_tiene_la_misma_forma_que_en_la_app(self):
        js = ("const M=require(process.argv[1]).loadCore();console.log(JSON.stringify(['cone','hemi','tori'].map(b=>{"
              "const g=M.tankGeom(Object.assign(M.defaultConfig().tank,{bottom:b}));return [b,g.hb,[0.02,0.1,0.25,0.5,0.9,1.4].map(z=>g.rAt(z))]})))")
        r = subprocess.run(["node", "-e", js, str(RAIZ / "tests/dump_engine.js")], capture_output=True, text=True, check=True)
        for fondo, hb, radios in json.loads(r.stdout):
            c = {"T": 2.0, "fondo": fondo, "angulo": 45.0}
            self.assertAlmostEqual(caso.alto_fondo(c), hb, places=9, msg=fondo)
            for z, esperado in zip((0.02, 0.1, 0.25, 0.5, 0.9, 1.4), radios):
                self.assertAlmostEqual(caso.radio(c, z), esperado, places=9, msg=f"{fondo} z={z}")

    def test_el_pedido_de_la_app_se_lee(self):
        q = urllib.parse.parse_qs(urllib.parse.urlparse(self.casos["ejemplo"]["url"]).query)
        p = pedido.leer_pedido(q["body"][0], q["title"][0])
        self.assertEqual(p["calidad"], "normal")
        self.assertNotIn("`", p["nombre"])
        self.assertNotIn("$", p["nombre"])
        self.assertAlmostEqual(caso.leer(p["cfg"])["D"], 0.67)

    def test_los_pedidos_raros_se_rechazan(self):
        for texto in ("", "hola", "```json\n{\"cfg\": 3}\n```", "x" * 7000, "[" * 5000):
            with self.assertRaises(caso.NoSoportado):
                pedido.leer_pedido(texto, "t")
        cfg = self.casos["ejemplo"]["cfg"]
        cfg = json.loads(json.dumps(cfg))
        cfg["imp"]["rpm"] = "90; #codeStream"
        limpio = pedido.filtrar(cfg)
        self.assertNotIn("rpm", limpio["imp"])
        with self.assertRaises(caso.NoSoportado):
            caso.leer(limpio)

    def test_arma_el_caso(self):
        with tempfile.TemporaryDirectory() as d:
            c = caso.armar(self.casos["ejemplo"]["cfg"], d, "rapida")
            for f in ("system/snappyHexMeshDict", "system/controlDict", "constant/MRFProperties", "0/U", "constant/triSurface/agitador.stl", "constant/triSurface/bafles.stl"):
                self.assertTrue((Path(d) / f).is_file(), f)
            self.assertLess(c["omega"], 0)


if __name__ == "__main__":
    unittest.main()
