"""Lee los resultados de OpenFOAM y genera números e imágenes. Requiere numpy y matplotlib."""
import math
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.tri as mtri
import numpy as np

FONDO, TINTA, TENUE = "#0b1016", "#eff4f8", "#9ba9b7"
plt.rcParams.update({"figure.facecolor": FONDO, "axes.facecolor": FONDO, "savefig.facecolor": FONDO, "text.color": TINTA,
                     "axes.labelcolor": TENUE, "xtick.color": TENUE, "ytick.color": TENUE, "axes.edgecolor": "#283644", "font.size": 10})


def _lista(ruta, vector=False):
    """internalField de un campo ASCII de OpenFOAM."""
    s = Path(ruta).read_text()
    m = re.search(r"internalField\s+nonuniform\s+List<\w+>\s*(\d+)\s*\(", s)
    if not m:
        u = re.search(r"internalField\s+uniform\s+(\([^)]*\)|[-\d.eE+]+)\s*;", s)
        return np.array([float(x) for x in u.group(1).strip("()").split()])
    n, i = int(m.group(1)), m.end()
    cuerpo = s[i:s.index("\n)", i)]
    a = np.fromstring(cuerpo.replace("(", " ").replace(")", " "), sep=" ")
    return a.reshape(n, 3) if vector else a


def _vtk(ruta):
    """Corte en VTK ASCII: puntos, triángulos y campos por punto."""
    t = Path(ruta).read_text().split()
    i = t.index("POINTS")
    n = int(t[i + 1])
    pts = np.array(t[i + 3:i + 3 + 3 * n], float).reshape(n, 3)
    i = t.index("POLYGONS")
    m = int(t[i + 1])
    j, tri = i + 3, []
    for _ in range(m):
        k = int(t[j])
        v = [int(x) for x in t[j + 1:j + 1 + k]]
        tri += [(v[0], v[q], v[q + 1]) for q in range(1, k - 1)]
        j += 1 + k
    campos = {}
    i = t.index("POINT_DATA")
    cuantos = int(t[i + 4])
    j = i + 5
    for _ in range(cuantos):
        nombre, comp, tam = t[j], int(t[j + 1]), int(t[j + 2])
        a = np.array(t[j + 4:j + 4 + comp * tam], float)
        campos[nombre] = a.reshape(tam, comp) if comp > 1 else a
        j += 4 + comp * tam
    return pts, np.array(tri), campos


def _figura(ancho, alto, titulo):
    fig, ax = plt.subplots(figsize=(ancho, alto), dpi=110)
    ax.set_aspect("equal")
    ax.set_title(titulo, color=TINTA, fontsize=11)
    ax.set_xlabel("m")
    return fig, ax


def _vertical(pts, a):
    """Coordenadas (distancia al eje con signo, altura) del corte vertical de azimut a."""
    return pts[:, 0] * math.cos(a) + pts[:, 1] * math.sin(a), pts[:, 2]


def _flechas(ax, x, y, ux, uy, paso):
    """Una flecha por casilla de una grilla regular, para que se lean."""
    ocupadas, elegidas = set(), []
    for i, (px, py) in enumerate(zip(x, y)):
        k = (round(px / paso), round(py / paso))
        if k not in ocupadas and math.hypot(px / paso - k[0], py / paso - k[1]) < 0.45:
            ocupadas.add(k)
            elegidas.append(i)
    e = np.array(elegidas)
    m = np.hypot(ux[e], uy[e])
    f = np.sqrt(m) / np.maximum(m, 1e-12)          # largo ∝ raíz de la velocidad: se ven las zonas lentas
    ax.quiver(x[e], y[e], ux[e] * f, uy[e] * f, color="white", alpha=0.8, width=0.0022, scale=28)


def flujo(caso, c, salida):
    salida = Path(salida)
    salida.mkdir(parents=True, exist_ok=True)
    ultimo = str(c["iteraciones"])
    filas = [l.split() for l in (caso / "postProcessing/par/0/moment.dat").read_text().splitlines() if not l.startswith("#")]
    mz = np.array([float(f[3]) for f in filas])
    cola = mz[-max(50, len(mz) // 5):]
    par = abs(cola.mean())
    N = c["rpm"] / 60
    potencia = par * abs(c["omega"])
    Np = potencia / (c["rho"] * N ** 3 * c["D"] ** 5)
    variacion = float(np.ptp(cola) / max(par, 1e-12))

    U = _lista(caso / ultimo / "U", vector=True)
    V = _lista(caso / ultimo / "V")
    rapidez = np.linalg.norm(U, axis=1)
    umbral = 0.05 * c["punta"]
    muerto = float(V[rapidez < umbral].sum() / V.sum())
    media = float((rapidez * V).sum() / V.sum())

    a = c["azimut_corte"]
    vmax = 0.5 * c["punta"]
    niveles = np.linspace(0, vmax, 25)
    T, H = c["T"], c["H"]
    ancho = 6.4
    if c["forma"] == "rect":
        T = max(c["L"], c["A"])
    alto = min(max(ancho * H / T, 3.6), 9)
    base = caso / "postProcessing/cortes" / ultimo

    pts, tri, campos = _vtk(base / "vertical.vtk")
    x, z = _vertical(pts, a)
    u = campos["U"]
    ux = u[:, 0] * math.cos(a) + u[:, 1] * math.sin(a)
    mag = np.linalg.norm(u, axis=1)
    malla = mtri.Triangulation(x, z, tri)
    fig, ax = _figura(ancho + 1, alto, "Velocidad en un corte vertical (m/s)")
    cs = ax.tricontourf(malla, mag, levels=niveles, cmap="viridis", extend="max")
    _flechas(ax, x, z, ux, u[:, 2], T / 26)
    fig.colorbar(cs, ax=ax, shrink=0.8, format="%.2f")
    fig.savefig(salida / "velocidad_vertical.png", bbox_inches="tight")
    plt.close(fig)

    fig, ax = _figura(ancho, alto, f"Zonas lentas: velocidad menor que {umbral:.2f} m/s")
    ax.tricontourf(malla, mag, levels=[0, umbral, max(mag.max(), umbral * 2)], colors=["#fb923c", "#16374a"])
    fig.savefig(salida / "zonas_lentas.png", bbox_inches="tight")
    plt.close(fig)

    pts, tri, campos = _vtk(base / "horizontal.vtk")
    u = campos["U"]
    mag = np.linalg.norm(u, axis=1)
    malla = mtri.Triangulation(pts[:, 0], pts[:, 1], tri)
    fig, ax = _figura(ancho + 1, ancho, f"Vista superior, a la altura del agitador (m/s)")
    cs = ax.tricontourf(malla, mag, levels=niveles, cmap="viridis", extend="max")
    _flechas(ax, pts[:, 0], pts[:, 1], u[:, 0], u[:, 1], T / 26)
    fig.colorbar(cs, ax=ax, shrink=0.8, format="%.2f")
    fig.savefig(salida / "velocidad_superior.png", bbox_inches="tight")
    plt.close(fig)

    return {"volumen_m3": float(f"{V.sum():.4g}"), "Np": round(float(Np), 3), "potencia_W": float(f"{potencia:.4g}"), "par_Nm": float(f"{par:.4g}"),
            "variacion_par": round(variacion, 4), "convergido": variacion < 0.05,
            "zona_lenta": round(muerto, 3), "umbral_lento_ms": round(umbral, 3), "velocidad_media_ms": round(media, 3),
            "celdas": int(len(V)), "iteraciones": c["iteraciones"], "calidad": c["calidad"], "Re": float(f"{c['Re']:.3g}"),
            "laminar": c["laminar"], "avisos": c["avisos"]}


def mezcla(caso, c, salida):
    salida = Path(salida)
    V = _lista(caso.parent / "flujo" / str(c["iteraciones"]) / "V")
    s0 = _lista(caso / "0/trazador")
    final = float((s0 * V).sum() / V.sum())
    datos = []
    for ruta in sorted(caso.glob("postProcessing/sondas/*/trazador")):
        datos += [[float(x) for x in l.split()] for l in ruta.read_text().splitlines() if not l.startswith("#")]
    datos = np.array(datos)
    t, rel = datos[:, 0], datos[:, 1:] / final
    desvio = np.abs(rel - 1).max(axis=1)
    fuera = np.nonzero(desvio > 0.05)[0]
    t95 = None
    if len(fuera) and fuera[-1] < len(t) - 1:
        t95 = float(f"{t[fuera[-1] + 1]:.3g}")

    fig, ax = plt.subplots(figsize=(7.4, 4), dpi=110)
    for i in range(rel.shape[1]):
        ax.plot(t, np.minimum(rel[:, i], 3), lw=1.2)
    ax.axhspan(0.95, 1.05, color="#2dd4bf", alpha=0.2)
    if t95:
        ax.axvline(t95, color="#fb923c", ls="--")
        ax.annotate(f"t95 = {t95:g} s", (t95, 2.6), color="#fb923c", ha="left", xytext=(5, 0), textcoords="offset points")
    ax.set_title("Concentración en 8 puntos del tanque (1 = mezcla uniforme)", color=TINTA, fontsize=11)
    ax.set_xlabel("tiempo (s)")
    ax.set_ylim(0, 3)
    fig.savefig(salida / "mezcla_curvas.png", bbox_inches="tight")
    plt.close(fig)

    cortes = sorted(caso.glob("postProcessing/cortes/*/vertical.vtk"), key=lambda p: float(p.parent.name))
    cortes = [p for p in cortes if float(p.parent.name) > 0]
    if cortes:
        elegidos = [cortes[min(i, len(cortes) - 1)] for i in (0, 1, 3, len(cortes) - 1)]
        T, H = c["T"], c["H"]
        fig, ejes = plt.subplots(1, 4, figsize=(11, max(2.6, min(11 / 4 * H / T, 6))), dpi=110)
        for ax, ruta in zip(ejes, elegidos):
            pts, tri, campos = _vtk(ruta)
            x, z = _vertical(pts, c["azimut_corte"])
            s = np.maximum(campos["trazador"] / final, 0)
            cs = ax.tricontourf(mtri.Triangulation(x, z, tri), s, levels=np.linspace(0, 2, 25), cmap="viridis", extend="max")
            ax.set_aspect("equal")
            ax.set_title(f"{float(ruta.parent.name):.3g} s", color=TINTA, fontsize=10)
            ax.axis("off")
        fig.colorbar(cs, ax=list(ejes), shrink=0.8, ticks=[0, 1, 2])
        fig.savefig(salida / "mezcla_cortes.png", bbox_inches="tight")
        plt.close(fig)

    return {"t95_s": t95, "desvio_final": round(float(desvio[-1]), 3), "tiempo_simulado_s": float(f"{t[-1]:.3g}")}
