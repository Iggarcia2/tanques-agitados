#!/usr/bin/env python3
"""Arma un caso de OpenFOAM (v1912) a partir de la configuración de la app.

Alcance: cilindro vertical (fondo plano, cónico, semiesférico o toriesférico) o tanque
rectangular; agitadores Rushton, palas inclinadas o paleta, con o sin bafles. Régimen estacionario con referencia rotante (MRF); la superficie libre
se trata como una tapa sin fricción (no se modela el vórtice); un solo líquido newtoniano.

Uso: caso.py configuracion.json carpeta_del_caso [--calidad rapida|normal]
"""
import json
import math
import sys
from pathlib import Path

TIPOS = {"rushton": "Rushton", "pbt": "Palas inclinadas", "paddle": "Paleta"}
CALIDAD = {   # celdas por diámetro de tanque en la malla base; niveles de refinamiento
    "rapida": {"base": 24, "tanque": 1, "rotor": 2, "palas": 3, "iter": 1500},
    "normal": {"base": 32, "tanque": 1, "rotor": 2, "palas": 3, "iter": 2500},
}


class NoSoportado(ValueError):
    """La configuración no se puede simular (el mensaje se muestra al usuario)."""


def numero(v, nombre, minimo, maximo):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v):
        raise NoSoportado(f"Falta un número válido en «{nombre}».")
    if not minimo <= v <= maximo:
        raise NoSoportado(f"«{nombre}» = {v:g} está fuera de lo que esta simulación admite ({minimo:g} a {maximo:g}).")
    return float(v)


def leer(cfg):
    """Valida la configuración (es un dato externo) y devuelve sólo lo que usa el caso."""
    try:
        tk, imp, baf, fl = cfg["tank"], cfg["imp"], cfg["baffles"], cfg["fluid"]
        shape, fondo, tipo = tk["shape"], tk["bottom"], imp["type"]
    except (KeyError, TypeError):
        raise NoSoportado("La configuración está incompleta.")
    if shape not in ("cyl", "rect") or (shape == "cyl" and fondo not in ("flat", "cone", "hemi", "tori")):
        raise NoSoportado("Esa forma de tanque no se puede simular.")
    if tipo not in TIPOS:
        raise NoSoportado("Por ahora sólo se simulan agitadores Rushton, de palas inclinadas y de paleta.")
    c = {"tipo": tipo, "forma": shape, "fondo": "flat" if shape == "rect" else fondo, "angulo": 45.0}
    if shape == "rect":
        L = c["L"] = numero(tk.get("L"), "largo del tanque", 0.2, 15)
        A = c["A"] = numero(tk.get("W"), "ancho del tanque", 0.2, 15)
        if not 1 / 3 <= L / A <= 3:
            raise NoSoportado("El largo y el ancho no pueden diferir en más de 3 veces.")
        T = c["T"] = 2 * math.sqrt(L * A / math.pi)          # diámetro equivalente, como en la app
    else:
        T = c["T"] = numero(tk.get("T"), "diámetro del tanque", 0.2, 15)
        if fondo == "cone":
            c["angulo"] = numero(tk.get("coneAngle"), "ángulo del fondo cónico", 10, 60)
    Ht = numero(tk.get("Ht"), "altura total", 0.1, 45)
    H = c["H"] = min(numero(tk.get("H"), "nivel de líquido", 0.1, 45), Ht)
    if not 0.3 <= H / T <= 3:
        raise NoSoportado("El nivel de líquido tiene que estar entre 0,3 y 3 veces el diámetro del tanque.")
    D = c["D"] = numero(imp.get("D"), "diámetro del agitador", 0.15 * T, 0.8 * T)
    c["rpm"] = numero(imp.get("rpm"), "rpm", 1, 1500)
    c["nb"] = int(numero(imp.get("nb"), "cantidad de palas", 2, 8))
    c["W"] = numero(imp.get("W"), "ancho de pala", 0.03 * D, 0.5 * D)
    c["theta"] = 90.0 if tipo != "pbt" else numero(imp.get("theta"), "ángulo de pala", 20, 90)
    c["dh"] = numero(imp.get("dh"), "diámetro del cubo", 0, 0.8 * D)
    c["t"] = numero(imp.get("t"), "espesor de pala", 0, 0.1 * D)
    c["sentido"] = -1 if imp.get("dir", "cw") == "cw" else 1       # horario visto desde arriba = omega negativa
    n = int(numero(imp.get("nImp", 1), "cantidad de impulsores", 1, 3))
    C = numero(imp.get("C"), "altura del agitador", 0, H)
    sep = numero(imp.get("spacing", D), "separación entre impulsores", 0, H) if n > 1 else 0
    c["zc"] = [C + i * sep for i in range(n)]
    c["hz"] = c["W"] * math.sin(math.radians(c["theta"]))
    if D / 2 > semiancho(c) - 0.02 * T:
        raise NoSoportado("El agitador no entra en el tanque.")
    if c["zc"][0] - c["hz"] / 2 < z_fondo(c, D / 2) + 0.02 * T or c["zc"][-1] + c["hz"] / 2 > H - 0.02 * T:
        raise NoSoportado("El agitador tiene que estar dentro del líquido, sin tocar el fondo ni la superficie.")
    if n > 1 and sep < c["hz"] * 1.2:
        raise NoSoportado("Los impulsores están demasiado juntos.")
    R = semiancho(c)
    c["bafles"] = None
    if baf.get("on") and baf.get("n", 0) >= 1:
        b = {"n": int(numero(baf.get("n"), "cantidad de bafles", 1, 8)), "w": numero(baf.get("w"), "ancho de bafle", 0.02 * T, 0.2 * T),
             "gap": numero(baf.get("gap", 0), "separación del bafle", 0, 0.1 * T)}
        b["z0"] = numero(baf.get("bd", 0), "altura inferior del bafle", 0, H)
        b["z1"] = min(b["z0"] + numero(baf.get("len"), "altura del bafle", 0, 45), H)
        if b["z1"] > b["z0"]:
            c["bafles"] = b
            if D / 2 > R - b["gap"] - b["w"] - 0.01 * T:
                raise NoSoportado("El agitador choca (o casi) con los bafles.")
    c["rho"] = numero(fl.get("rho"), "densidad", 300, 3000)
    c["mu"] = numero(fl.get("mu"), "viscosidad", 1e-4, 100)
    c["Re"] = c["rho"] * (c["rpm"] / 60) * D * D / c["mu"]
    c["omega"] = c["sentido"] * 2 * math.pi * c["rpm"] / 60
    c["punta"] = math.pi * D * c["rpm"] / 60
    avisos = []
    if fl.get("solids", {}).get("on") or fl.get("gas", {}).get("on"):
        avisos.append("Se simula el líquido solo: los sólidos y el gas no se modelan.")
    if 300 <= c["Re"] < 1e4:
        avisos.append("Régimen de transición: el modelo de turbulencia es poco fiable aquí.")
    c["laminar"] = c["Re"] < 300
    c["avisos"] = avisos
    return c


# ---------------------------------------------------------------- forma del tanque (igual que tankGeom de la app)
def semiancho(c):
    """Distancia del eje a la pared más cercana."""
    return min(c["L"], c["A"]) / 2 if c["forma"] == "rect" else c["T"] / 2


def alto_fondo(c):
    T, R, f = c["T"], c["T"] / 2, c["fondo"]
    if f == "hemi":
        return R
    if f == "cone":
        return R * math.tan(math.radians(c["angulo"]))
    if f == "tori":                                       # DIN 28011: corona = D, nudillo = 0,1·D
        rc, rk = T, 0.1 * T
        return rc - math.sqrt((rc - rk) ** 2 - (R - rk) ** 2)
    return 0.0


def radio(c, z):
    """Radio interior de un tanque cilíndrico a la altura z."""
    T, R, hb, f = c["T"], c["T"] / 2, alto_fondo(c), c["fondo"]
    if hb <= 0 or z >= hb:
        return R
    z = max(z, 0.0)
    if f == "hemi":
        return math.sqrt(max(0.0, 2 * R * z - z * z))
    if f == "cone":
        return z / math.tan(math.radians(c["angulo"]))
    rc, rk = T, 0.1 * T
    zj = rc + rc * (hb - rc) / (rc - rk)
    if z <= zj:
        return math.sqrt(max(0.0, 2 * rc * z - z * z))
    return (R - rk) + math.sqrt(max(0.0, rk * rk - (hb - z) ** 2))


def z_fondo(c, r):
    """Altura del fondo a una distancia r del eje."""
    hb = alto_fondo(c)
    if hb <= 0 or r <= 0:
        return 0.0
    lo, hi = 0.0, hb
    for _ in range(50):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if radio(c, m) < r else (lo, m)
    return (lo + hi) / 2


def revolucion(c, z_alto, n=120):
    """Pared de un cilindro con fondo, como superficie de revolución."""
    hb = alto_fondo(c)
    zs = [hb * (i / 40) ** 2 for i in range(41)] + [z_alto]
    ang = [(math.cos(2 * math.pi * i / n), math.sin(2 * math.pi * i / n)) for i in range(n + 1)]
    tri = []
    for z0, z1 in zip(zs, zs[1:]):
        r0, r1 = radio(c, z0), radio(c, z1)
        for (c0, s0), (c1, s1) in zip(ang, ang[1:]):
            a, b = (r0 * c0, r0 * s0, z0), (r0 * c1, r0 * s1, z0)
            d, e = (r1 * c1, r1 * s1, z1), (r1 * c0, r1 * s0, z1)
            if r0 > 1e-9:
                tri.append((a, b, d))
            tri.append((a, d, e))
    return tri


# ---------------------------------------------------------------- geometría (STL)
def caja(cx, ejes, medidas):
    """12 triángulos de un prisma centrado en cx con ejes unitarios y medidas totales."""
    p = []
    for i in (-1, 1):
        for j in (-1, 1):
            for k in (-1, 1):
                p.append(tuple(cx[a] + 0.5 * (i * medidas[0] * ejes[0][a] + j * medidas[1] * ejes[1][a] + k * medidas[2] * ejes[2][a]) for a in range(3)))
    caras = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return [t for a, b, c, d in caras for t in ((p[a], p[b], p[c]), (p[a], p[c], p[d]))]


def cilindro(r, z0, z1, n=72, tapas=True):
    pts = [(r * math.cos(2 * math.pi * i / n), r * math.sin(2 * math.pi * i / n)) for i in range(n)]
    tri = []
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        tri += [((*a, z0), (*b, z0), (*b, z1)), ((*a, z0), (*b, z1), (*a, z1))]
        if tapas:
            tri += [((0, 0, z0), (*b, z0), (*a, z0)), ((0, 0, z1), (*a, z1), (*b, z1))]
    return tri


def escribir_stl(ruta, nombre, triangulos):
    with open(ruta, "w") as f:
        f.write(f"solid {nombre}\n")
        for a, b, c in triangulos:
            u = [b[i] - a[i] for i in range(3)]
            v = [c[i] - a[i] for i in range(3)]
            n = (u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0])
            m = math.sqrt(sum(x * x for x in n)) or 1
            f.write(" facet normal %.6g %.6g %.6g\n  outer loop\n" % tuple(x / m for x in n))
            for p in (a, b, c):
                f.write("   vertex %.8g %.8g %.8g\n" % p)
            f.write("  endloop\n endfacet\n")
        f.write(f"endsolid {nombre}\n")


def geometria(c, celda_palas):
    T, D, H, R = c["T"], c["D"], c["H"], c["T"] / 2
    esp = max(c["t"], 1.3 * celda_palas)                 # la pala debe tener al menos una celda de espesor
    rotor = []
    r_cubo = max(c["dh"] / 2, 0.02 * T)
    r_eje = max(min(r_cubo * 0.5, 0.02 * T), 1.5 * celda_palas)
    th = math.radians(c["theta"])
    for zc in c["zc"]:
        if c["tipo"] == "rushton":                        # disco de 3/4 D y palas desde dh/2 hasta D/2
            rotor += cilindro(0.375 * D, zc - esp / 2, zc + esp / 2)
            r0 = max(c["dh"] / 2, 0.25 * D)
            r_cubo_i = max(0.08 * D, r_eje * 1.5)
        else:
            r0 = r_cubo * 0.9
            r_cubo_i = r_cubo
        alto_cubo = max(c["hz"] * 0.8, 3 * celda_palas)
        rotor += cilindro(r_cubo_i, zc - alto_cubo / 2, zc + alto_cubo / 2)
        for j in range(c["nb"]):
            a = 2 * math.pi * j / c["nb"] + math.pi / c["nb"]
            radial = (math.cos(a), math.sin(a), 0)
            avance = (-math.sin(a) * c["sentido"], math.cos(a) * c["sentido"], 0)   # dirección de giro
            # la cuerda sube hacia el borde de ataque: con palas inclinadas el bombeo es hacia abajo
            cuerda = (math.cos(th) * avance[0], math.cos(th) * avance[1], math.sin(th))
            normal = (radial[1] * cuerda[2] - radial[2] * cuerda[1], radial[2] * cuerda[0] - radial[0] * cuerda[2], radial[0] * cuerda[1] - radial[1] * cuerda[0])
            largo = D / 2 - r0
            rm = r0 + largo / 2
            rotor += caja((rm * radial[0], rm * radial[1], zc), (radial, cuerda, normal), (largo, c["W"], esp))
    eje = cilindro(r_eje, c["zc"][0], H + 0.1 * H)
    if c["forma"] == "rect":
        x, y = c["L"] / 2, c["A"] / 2
        esq = [(-x, -y), (x, -y), (x, y), (-x, y)]
        pared = [t for (a, b), (d, e) in zip(esq, esq[1:] + esq[:1])
                 for t in (((a, b, -0.1 * H), (d, e, -0.1 * H), (d, e, 1.1 * H)), ((a, b, -0.1 * H), (d, e, 1.1 * H), (a, b, 1.1 * H)))]
    elif c["fondo"] == "flat":
        pared = cilindro(R, -0.1 * H, 1.1 * H, n=120, tapas=False)
    else:
        pared = revolucion(c, 1.1 * H)
    bafles = []
    b = c["bafles"]
    if b:
        tb = max(T / 100, 1.3 * celda_palas * 2)
        z0 = b["z0"] - (0.05 * H if b["z0"] <= 1e-9 else 0)
        z1 = b["z1"] + (0.05 * H if b["z1"] >= H - 1e-9 else 0)
        for j in range(b["n"]):
            a = 2 * math.pi * j / b["n"]
            radial, tang = (math.cos(a), math.sin(a), 0), (-math.sin(a), math.cos(a), 0)
            wr = R
            if c["forma"] == "rect":                      # distancia a la pared en esa dirección
                wr = min(c["L"] / 2 / max(abs(radial[0]), 1e-6), c["A"] / 2 / max(abs(radial[1]), 1e-6))
            extra = 0.03 * T + tb if b["gap"] < 1e-9 else 0      # si toca la pared se hunde un poco en ella
            largo = b["w"] + extra
            rm = wr - b["gap"] - b["w"] + largo / 2
            bafles += caja((rm * radial[0], rm * radial[1], (z0 + z1) / 2), (radial, tang, (0, 0, 1)), (largo, tb, z1 - z0))
    return {"pared": pared, "agitador": rotor, "eje": eje, "bafles": bafles}


def zona_rotor(c):
    """Cilindros (radio, z0, z1) donde el fluido se resuelve en el marco que gira."""
    D, H, R = c["D"], c["H"], semiancho(c)
    r = 0.62 * D
    if c["bafles"]:
        r = min(r, (D / 2 + R - c["bafles"]["gap"] - c["bafles"]["w"]) / 2)
    r = min(r, (D / 2 + R) / 2)
    medio = c["hz"] / 2 + 0.12 * D
    zonas = []
    for zc in c["zc"]:
        z0, z1 = max(zc - medio, 0.01 * H), min(zc + medio, 0.99 * H)
        if zonas and z0 <= zonas[-1][2]:
            zonas[-1] = (r, zonas[-1][1], z1)
        else:
            zonas.append((r, z0, z1))
    return zonas


# ---------------------------------------------------------------- diccionarios
def cabecera(clase, objeto):
    return f"FoamFile\n{{\n    version 2.0;\n    format ascii;\n    class {clase};\n    object {objeto};\n}}\n\n"


def escribir(caso, ruta, clase, texto):
    p = caso / ruta
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(cabecera(clase, p.name) + texto)


def mallas(caso, c, q):
    T, H = c["T"], c["H"]
    h = T / q["base"]
    rect = c["forma"] == "rect"
    ax, ay = (0.55 * c["L"], 0.55 * c["A"]) if rect else (0.55 * T, 0.55 * T)
    nx, ny = max(8, round(2 * ax / h)), max(8, round(2 * ay / h))
    z0 = 0.0 if c["fondo"] == "flat" else -2 * h          # los fondos curvos quedan enteros dentro de la malla
    nz = max(8, round((H - z0) / h))
    escribir(caso, "system/blockMeshDict", "dictionary", f"""
convertToMeters 1;
vertices ( (-{ax} -{ay} {z0}) ({ax} -{ay} {z0}) ({ax} {ay} {z0}) (-{ax} {ay} {z0}) (-{ax} -{ay} {H}) ({ax} -{ay} {H}) ({ax} {ay} {H}) (-{ax} {ay} {H}) );
blocks ( hex (0 1 2 3 4 5 6 7) ({nx} {ny} {nz}) simpleGrading (1 1 1) );
edges ();
boundary
(
    bottom {{ type wall; faces ((0 3 2 1)); }}
    top    {{ type patch; faces ((4 5 6 7)); }}
    sides  {{ type patch; faces ((0 1 5 4) (1 2 6 5) (2 3 7 6) (3 0 4 7)); }}
);
""")
    nombres = [n for n in ("pared", "agitador", "eje", "bafles") if n != "bafles" or c["bafles"]]
    niveles = {"pared": q["tanque"], "agitador": q["palas"], "eje": q["rotor"], "bafles": q["rotor"]}
    geom = "\n".join(f"    {n}.stl {{ type triSurfaceMesh; name {n}; }}" for n in nombres)
    zonas = zona_rotor(c)
    for i, (r, z0, z1) in enumerate(zonas):
        geom += f"\n    zona{i} {{ type searchableCylinder; point1 (0 0 {z0}); point2 (0 0 {z1}); radius {r}; }}"
    if rect:
        geom += f"\n    liquido {{ type searchableBox; min (-{c['L'] / 2} -{c['A'] / 2} -{H}); max ({c['L'] / 2} {c['A'] / 2} {2 * H}); }}"
    else:
        geom += f"\n    liquido {{ type searchableCylinder; point1 (0 0 -{H}); point2 (0 0 {2 * H}); radius {T / 2}; }}"
    sup = "\n".join(f"        {n} {{ level ({niveles[n]} {niveles[n]}); patchInfo {{ type wall; }} }}" for n in nombres)
    reg = "\n".join(f"        zona{i} {{ mode inside; levels ((1e15 {q['rotor']})); }}" for i in range(len(zonas)))
    reg += f"\n        liquido {{ mode inside; levels ((1e15 {q['tanque']})); }}"
    rd = 0.74 * semiancho(c)
    dentro = (rd * math.cos(0.3), rd * math.sin(0.3), 0.913 * H)
    escribir(caso, "system/snappyHexMeshDict", "dictionary", f"""
castellatedMesh true;
snap true;
addLayers false;
geometry
{{
{geom}
}}
castellatedMeshControls
{{
    maxLocalCells 2000000;
    maxGlobalCells 3000000;
    minRefinementCells 0;
    nCellsBetweenLevels 2;
    features ();
    refinementSurfaces
    {{
{sup}
    }}
    resolveFeatureAngle 30;
    refinementRegions
    {{
{reg}
    }}
    locationInMesh ({dentro[0]:.6f} {dentro[1]:.6f} {dentro[2]:.6f});
    allowFreeStandingZoneFaces true;
}}
snapControls {{ nSmoothPatch 3; tolerance 2.0; nSolveIter 60; nRelaxIter 5; nFeatureSnapIter 10; implicitFeatureSnap true; explicitFeatureSnap false; multiRegionFeatureSnap false; }}
addLayersControls {{ relativeSizes true; layers {{}} expansionRatio 1.2; finalLayerThickness 0.3; minThickness 0.1; nGrow 0; featureAngle 60; nRelaxIter 3; nSmoothSurfaceNormals 1; nSmoothNormals 3; nSmoothThickness 10; maxFaceThicknessRatio 0.5; maxThicknessToMedialRatio 0.3; minMedianAxisAngle 90; nBufferCellsNoExtrude 0; nLayerIter 50; }}
meshQualityControls
{{
    maxNonOrtho 65; maxBoundarySkewness 20; maxInternalSkewness 4; maxConcave 80; minVol 1e-13; minTetQuality 1e-15;
    minArea -1; minTwist 0.02; minDeterminant 0.001; minFaceWeight 0.05; minVolRatio 0.01; minTriangleTwist -1;
    nSmoothScale 4; errorReduction 0.75;
}}
mergeTolerance 1e-6;
""")
    acciones = ""
    for i, (r, z0, z1) in enumerate(zonas):
        acciones += f"""    {{ name rotorCeldas; type cellSet; action {'new' if i == 0 else 'add'}; source cylinderToCell;
      sourceInfo {{ p1 (0 0 {z0}); p2 (0 0 {z1}); radius {r}; }} }}
"""
    acciones += "    { name rotor; type cellZoneSet; action new; source setToCellZone; sourceInfo { set rotorCeldas; } }\n"
    escribir(caso, "system/topoSetDict", "dictionary", "actions\n(\n" + acciones + ");\n")


def campos(caso, c):
    U0, D, nu = c["punta"], c["D"], c["mu"] / c["rho"]
    k0 = max((0.05 * U0) ** 2, 1e-8)
    e0 = 0.09 ** 0.75 * k0 ** 1.5 / (0.1 * D)
    w = f"origin (0 0 0); axis (0 0 1); omega {c['omega']:.8g};"
    bafles = "    bafles { type %s; }\n" if c["bafles"] else "%.0s"

    def campo(nombre, clase, dim, interno, patches):
        cuerpo = "".join(f"    {p} {{ {v} }}\n" for p, v in patches)
        escribir(caso, f"0/{nombre}", clase, f"dimensions {dim};\ninternalField uniform {interno};\nboundaryField\n{{\n{cuerpo}}}\n")

    plano = c["fondo"] == "flat"
    paredes = ["pared", "agitador"] + (["bottom"] if plano else []) + (["bafles"] if c["bafles"] else [])
    del bafles
    campo("U", "volVectorField", "[0 1 -1 0 0 0 0]", "(0 0 0)",
          [(p, "type noSlip;") for p in paredes] + [("eje", f"type rotatingWallVelocity; {w} value uniform (0 0 0);"), ("top", "type slip;"), ('"sides.*"', "type noSlip;")])
    cero = "type zeroGradient;"
    campo("p", "volScalarField", "[0 2 -2 0 0 0 0]", "0", [('".*"', cero)])
    muros = paredes + ["eje"]
    for nombre, val, fn, dim in (("k", k0, "kqRWallFunction", "[0 2 -2 0 0 0 0]"), ("epsilon", e0, "epsilonWallFunction", "[0 2 -3 0 0 0 0]")):
        campo(nombre, "volScalarField", dim, f"{val:.6g}", [(p, f"type {fn}; value uniform {val:.6g};") for p in muros] + [("top", cero), ('"sides.*"', cero)])
    campo("nut", "volScalarField", "[0 2 -1 0 0 0 0]", "0",
          [(p, "type nutkWallFunction; value uniform 0;") for p in muros] + [("top", "type calculated; value uniform 0;"), ('"sides.*"', "type calculated; value uniform 0;")])
    campo("trazador", "volScalarField", "[0 0 0 0 0 0 0]", "0", [('".*"', cero)])
    fijas = " ".join(p for p in paredes if p != "agitador")
    escribir(caso, "constant/MRFProperties", "dictionary", f"""
MRF1
{{
    cellZone rotor;
    active yes;
    nonRotatingPatches ({fijas});
    {w}
}}
""")
    escribir(caso, "constant/transportProperties", "dictionary", f"transportModel Newtonian;\nnu {nu:.8g};\n")
    modelo = "simulationType laminar;\n" if c["laminar"] else "simulationType RAS;\nRAS { RASModel realizableKE; turbulence on; printCoeffs off; }\n"
    escribir(caso, "constant/turbulenceProperties", "dictionary", modelo)


def sistema(caso, c, q, nucleos):
    r = c["rho"]
    fuerzas = f"""
    par
    {{
        type forces;
        libs (forces);
        patches (agitador eje);
        rho rhoInf;
        rhoInf {r};
        CofR (0 0 0);
        writeControl timeStep;
        writeInterval 1;
        log false;
    }}
"""
    corte = math.pi / c["nb"] / 2 if not c["bafles"] else math.pi / c["bafles"]["n"]   # plano vertical entre bafles
    c["azimut_corte"] = corte
    superficies = f"""
    cortes
    {{
        type surfaces;
        libs (sampling);
        writeControl writeTime;
        surfaceFormat vtk;
        formatOptions {{ vtk {{ legacy true; format ascii; }} }}
        fields (U);
        interpolationScheme cellPoint;
        surfaces
        {{
            vertical {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 0 0); normal ({-math.sin(corte):.8f} {math.cos(corte):.8f} 0); }} interpolate true; }}
            horizontal {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 0 {c['zc'][0]:.8f}); normal (0 0 1); }} interpolate true; }}
        }}
    }}
"""
    escribir(caso, "system/controlDict", "dictionary", f"""
application simpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime {q['iter']};
deltaT 1;
writeControl timeStep;
writeInterval {q['iter']};
purgeWrite 0;
writeFormat ascii;
writePrecision 8;
writeCompression off;
timeFormat general;
timePrecision 8;
runTimeModifiable false;
functions
{{{fuerzas}{superficies}}}
""")
    escribir(caso, "system/fvSchemes", "dictionary", """
ddtSchemes { default steadyState; }
gradSchemes { default Gauss linear; grad(U) cellLimited Gauss linear 1; }
divSchemes
{
    default none;
    div(phi,U) bounded Gauss linearUpwind grad(U);
    div(phi,k) bounded Gauss upwind;
    div(phi,epsilon) bounded Gauss upwind;
    div((nuEff*dev2(T(grad(U))))) Gauss linear;
}
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""")
    escribir(caso, "system/fvSolution", "dictionary", """
solvers
{
    p { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.05; }
    "(U|k|epsilon)" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
SIMPLE { nNonOrthogonalCorrectors 0; consistent yes; pRefCell 0; pRefValue 0; }
relaxationFactors { equations { U 0.7; "(k|epsilon)" 0.5; } }
""")
    escribir(caso, "system/decomposeParDict", "dictionary", f"numberOfSubdomains {nucleos};\nmethod hierarchical;\nhierarchicalCoeffs {{ n (2 {nucleos // 2} 1); delta 0.001; order xyz; }}\n")


def armar(cfg, caso, calidad="normal", nucleos=4):
    c = leer(cfg)
    q = CALIDAD[calidad]
    caso = Path(caso)
    celda_palas = c["T"] / q["base"] / 2 ** q["palas"]
    (caso / "constant/triSurface").mkdir(parents=True, exist_ok=True)
    for nombre, tri in geometria(c, celda_palas).items():
        if tri:
            escribir_stl(caso / f"constant/triSurface/{nombre}.stl", nombre, tri)
    mallas(caso, c, q)
    campos(caso, c)
    sistema(caso, c, q, nucleos)
    c.update(calidad=calidad, iteraciones=q["iter"], nucleos=nucleos)
    (caso / "datos.json").write_text(json.dumps(c, indent=1))
    return c


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    calidad = "rapida" if "rapida" in sys.argv else "normal"
    try:
        armar(json.loads(Path(args[0]).read_text()), args[1], calidad)
    except NoSoportado as e:
        sys.exit(f"NO SOPORTADO: {e}")
