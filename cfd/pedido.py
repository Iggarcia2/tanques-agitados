#!/usr/bin/env python3
"""Pedidos de simulación que llegan desde GitHub y publicación de sus resultados.

El texto de un pedido es un dato externo: se lee como JSON, se filtra a los campos conocidos
y lo valida caso.leer antes de usarlo. Nunca se ejecuta ni se pega en una orden.

  pedido.py leer   salida.json                  (lee PEDIDO_TEXTO y PEDIDO_TITULO del entorno)
  pedido.py estado ID ESTADO pedido.json [carpeta_resultados] [mensaje]
  pedido.py borrar ID
"""
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import caso

RAMA = "resultados"
CAMPOS = {
    "tank": ("shape", "T", "L", "W", "bottom", "coneAngle", "Ht", "H"),
    "baffles": ("on", "n", "w", "len", "gap", "bd"),
    "imp": ("type", "D", "nImp", "spacing", "rpm", "dir", "C", "W", "nb", "theta", "dh", "t"),
    "fluid": ("rho", "mu"),
}
PALABRA = re.compile(r"^[a-z]{1,12}$")


def filtrar(cfg):
    """Deja sólo los campos conocidos, con números, booleanos o palabras cortas."""
    if not isinstance(cfg, dict):
        raise caso.NoSoportado("El pedido no contiene una configuración.")
    out = {}
    for grupo, claves in CAMPOS.items():
        g = cfg.get(grupo)
        if not isinstance(g, dict):
            raise caso.NoSoportado(f"Falta el grupo «{grupo}» en la configuración.")
        out[grupo] = {k: g[k] for k in claves if k in g and (isinstance(g[k], (int, float)) or (isinstance(g[k], str) and PALABRA.match(g[k])))}
    for extra in ("solids", "gas"):
        v = cfg["fluid"].get(extra)
        out["fluid"][extra] = {"on": bool(isinstance(v, dict) and v.get("on"))}
    return out


def limpiar_nombre(s):
    s = re.sub(r"^\s*\[simulacion\]\s*", "", str(s or ""), flags=re.I)
    return re.sub(r"[^\w .,·×()/+-]", "", s).strip()[:60] or "Simulación"


def leer_pedido(texto, titulo):
    if len(texto) > 6000:
        raise caso.NoSoportado("El pedido es demasiado largo.")
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", texto, re.S)
    try:
        datos = json.loads(m.group(1) if m else texto)
    except (ValueError, RecursionError):
        raise caso.NoSoportado("No se pudo leer la configuración del pedido.")
    calidad = datos.get("calidad") if isinstance(datos, dict) else None
    cfg = filtrar(datos.get("cfg") if isinstance(datos, dict) else None)
    return {"nombre": limpiar_nombre(titulo), "calidad": "normal" if calidad == "normal" else "rapida", "cfg": cfg}


def git(*args, cwd, check=True):
    return subprocess.run(["git", *args], cwd=cwd, check=check, capture_output=True, text=True)


def validar_id(ident):
    if not re.match(r"^[a-z0-9-]{1,30}$", ident):
        raise ValueError("identificador inválido")


def en_rama(cambiar, mensaje):
    """Baja la rama de resultados, aplica cambiar(raiz), rehace el índice y sube. Reintenta si hubo otro a la vez."""
    for intento in range(5):
        tmp = Path(tempfile.mkdtemp())
        try:
            url = git("config", "--get", "remote.origin.url", cwd=".").stdout.strip()
            copia = git("clone", "--depth", "1", "--branch", RAMA, url, str(tmp / "r"), cwd=".", check=False)
            raiz = tmp / "r"
            if copia.returncode:                       # primera vez: rama nueva sin historia
                raiz.mkdir(exist_ok=True)
                git("init", "-q", "-b", RAMA, cwd=raiz)
                git("remote", "add", "origin", url, cwd=raiz)
            cab = git("config", "--get-regexp", r"^http\..*\.extraheader$", cwd=".", check=False).stdout.split("\n")
            for linea in filter(None, cab):            # credencial que dejó actions/checkout
                k, v = linea.split(" ", 1)
                git("config", k, v, cwd=raiz)
            git("config", "user.name", "github-actions[bot]", cwd=raiz)
            git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com", cwd=raiz)
            cambiar(raiz)
            todos = [json.loads(p.read_text()) for p in raiz.glob("sim/*/estado.json")]
            todos.sort(key=lambda d: d.get("fecha", ""), reverse=True)
            (raiz / "index.json").write_text(json.dumps(todos[:50], ensure_ascii=False))
            (raiz / "README.md").write_text("Resultados de las simulaciones que muestra la app. Se generan solos.\n")
            git("add", "-A", cwd=raiz)
            git("commit", "-q", "--allow-empty", "-m", mensaje, cwd=raiz)
            if git("push", "-q", "origin", RAMA, cwd=raiz, check=False).returncode == 0:
                return
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
        time.sleep(5 * (intento + 1))
    raise RuntimeError("No se pudo publicar en la rama de resultados.")


def publicar(ident, estado, pedido, resultados=None, mensaje=""):
    """Guarda el estado (y las imágenes) de una simulación."""
    validar_id(ident)

    def cambiar(raiz):
        carpeta = raiz / "sim" / ident
        carpeta.mkdir(parents=True, exist_ok=True)
        previo = json.loads((carpeta / "estado.json").read_text()) if (carpeta / "estado.json").exists() else {}
        dato = {**previo, "id": ident, "estado": estado, "mensaje": mensaje[:300],
                "fecha": previo.get("fecha") or datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), **pedido}
        if resultados and Path(resultados).is_dir():
            for f in Path(resultados).iterdir():
                if f.suffix == ".png":
                    shutil.copy(f, carpeta / f.name)
            r = Path(resultados) / "resultado.json"
            if r.exists():
                dato["resultado"] = json.loads(r.read_text())
            dato["imagenes"] = sorted(f.name for f in carpeta.glob("*.png"))
        (carpeta / "estado.json").write_text(json.dumps(dato, indent=1, ensure_ascii=False))

    en_rama(cambiar, f"Simulación {ident}: {estado}")


def borrar(ident):
    """Quita una simulación de la lista y sus archivos (la historia de git la conserva)."""
    validar_id(ident)
    en_rama(lambda raiz: shutil.rmtree(raiz / "sim" / ident, ignore_errors=True), f"Simulación {ident}: borrada")


if __name__ == "__main__":
    if sys.argv[1] == "leer":
        try:
            p = leer_pedido(os.environ.get("PEDIDO_TEXTO", ""), os.environ.get("PEDIDO_TITULO", ""))
            Path(sys.argv[2]).write_text(json.dumps(p, ensure_ascii=False))
            caso.leer(p["cfg"])
        except caso.NoSoportado as e:
            Path(sys.argv[2] + ".error").write_text(str(e))
            sys.exit(f"NO SOPORTADO: {e}")
    elif sys.argv[1] == "estado":
        ident, estado, archivo = sys.argv[2:5]
        pedido = json.loads(Path(archivo).read_text()) if Path(archivo).exists() else {"nombre": "Simulación"}
        publicar(ident, estado, pedido, sys.argv[5] if len(sys.argv) > 5 else None, sys.argv[6] if len(sys.argv) > 6 else "")
    elif sys.argv[1] == "borrar":
        borrar(sys.argv[2])
    else:
        sys.exit(__doc__)
