#!/usr/bin/env python3
"""Corre la simulación completa: malla, flujo estacionario y mezcla de un trazador.

Uso: correr.py configuracion.json carpeta_de_trabajo carpeta_de_resultados [--calidad rapida|normal]
OpenFOAM se ejecuta con la imagen oficial de OpenCFD en Docker.
"""
import json
import math
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import analizar
import caso as generador

IMAGEN = os.environ.get("OPENFOAM_IMAGEN", "opencfd/openfoam-default:2312")


def foam(carpeta, orden, registro, limite):
    """Ejecuta una orden de OpenFOAM dentro del contenedor, con el caso montado en /caso."""
    cmd = ["docker", "run", "--rm", "--user", f"{os.getuid()}:{os.getgid()}", "-e", "OMPI_ALLOW_RUN_AS_ROOT=1", "-e", "OMPI_ALLOW_RUN_AS_ROOT_CONFIRM=1", "-v", f"{Path(carpeta).resolve()}:/caso", "-w", "/caso",
           "--entrypoint", "/bin/bash", IMAGEN, "-c", f"source /usr/lib/openfoam/openfoam*/etc/bashrc; export HOME=/tmp; {orden}"]
    t0 = time.time()
    with open(Path(carpeta) / registro, "w") as f:
        r = subprocess.run(cmd, stdout=f, stderr=subprocess.STDOUT, timeout=limite)
    print(f"  {registro}: {time.time() - t0:.0f} s", flush=True)
    if r.returncode:
        cola = (Path(carpeta) / registro).read_text(errors="replace").splitlines()[-30:]
        print("\n".join(cola))
        raise RuntimeError(f"Falló el paso «{registro.replace('log.', '')}» de la simulación.")


def paralelo(programa, n):
    return f"mpirun -np {n} --oversubscribe --bind-to none {programa} -parallel"


def preparar_mezcla(flujo, mezcla, c, duracion, dt):
    """Caso transitorio con el flujo congelado: sólo se transporta el trazador."""
    ultimo = str(c["iteraciones"])
    shutil.rmtree(mezcla, ignore_errors=True)
    mezcla.mkdir(parents=True)
    shutil.copytree(flujo / "constant", mezcla / "constant")
    (mezcla / "system").mkdir()
    for f in ("decomposeParDict",):
        shutil.copy(flujo / "system" / f, mezcla / "system" / f)
    (mezcla / "0").mkdir()
    for f in ("U", "p", "k", "epsilon", "nut", "phi"):
        if (flujo / ultimo / f).exists():
            shutil.copy(flujo / ultimo / f, mezcla / "0" / f)
    shutil.copy(flujo / "0" / "trazador", mezcla / "0" / "trazador")
    T, H = c["T"], c["H"]
    Rx, Ry = (c["L"] / 2, c["A"] / 2) if c["forma"] == "rect" else (T / 2, T / 2)
    R = generador.semiancho(c)
    a = c["azimut_corte"]
    pos = (0.6 * R * math.cos(a), 0.6 * R * math.sin(a), H - 0.1 * T)
    cab = generador.cabecera
    (mezcla / "system/setFieldsDict").write_text(cab("dictionary", "setFieldsDict") + f"""
defaultFieldValues ( volScalarFieldValue trazador 0 );
regions ( sphereToCell {{ origin ({pos[0]} {pos[1]} {pos[2]}); radius {0.08 * T}; fieldValues ( volScalarFieldValue trazador 1 ); }} );
""")
    sondas = []
    for fr, fz, az in ((0.3, 0.12, 0.4), (0.8, 0.12, 2.0), (0.5, 0.35, 3.6), (0.8, 0.5, 5.2), (0.3, 0.65, 1.2), (0.8, 0.88, 4.4), (0.5, 0.88, 2.8), (0.65, 0.25, 4.9)):
        x, y = fr * Rx * math.cos(az), fr * Ry * math.sin(az)
        zb = generador.z_fondo(c, math.hypot(x, y)) if c["forma"] == "cyl" else 0.0   # sobre el fondo curvo
        sondas.append(f"({x:.6f} {y:.6f} {zb + fz * (H - zb):.6f})")
    difusion = "D 1e-09;" if c["laminar"] else "nut nut; alphaD 1; alphaDt 1.43;"
    cada = max(1, round(duracion / dt / 8))
    (mezcla / "system/controlDict").write_text(cab("dictionary", "controlDict") + f"""
application pimpleFoam;
startFrom startTime;
startTime 0;
stopAt endTime;
endTime {duracion:.6g};
deltaT {dt:.6g};
writeControl timeStep;
writeInterval {cada};
purgeWrite 1;
writeFormat ascii;
writePrecision 8;
writeCompression off;
timeFormat general;
timePrecision 8;
runTimeModifiable false;
functions
{{
    transporte
    {{
        type scalarTransport;
        libs (solverFunctionObjects);
        field trazador;
        {difusion}
        resetOnStartUp false;
        writeControl writeTime;
    }}
    sondas
    {{
        type probes;
        libs (sampling);
        fields (trazador);
        probeLocations ( {' '.join(sondas)} );
        writeControl timeStep;
        writeInterval 2;
    }}
    mezclado
    {{
        type volFieldValue;
        libs (fieldFunctionObjects);
        fields (trazador);
        operation CoV;
        regionType all;
        writeControl timeStep;
        writeInterval 2;
        writeFields false;
        log false;
    }}
    cortes
    {{
        type surfaces;
        libs (sampling);
        writeControl writeTime;
        surfaceFormat vtk;
        formatOptions {{ vtk {{ legacy true; format ascii; }} }}
        fields (trazador);
        interpolationScheme cellPoint;
        surfaces {{ vertical {{ type cuttingPlane; planeType pointAndNormal; pointAndNormalDict {{ point (0 0 0); normal ({-math.sin(a):.8f} {math.cos(a):.8f} 0); }} interpolate true; }} }}
    }}
}}
""")
    (mezcla / "system/fvSchemes").write_text(cab("dictionary", "fvSchemes") + """
ddtSchemes { default Euler; }
gradSchemes { default Gauss linear; }
divSchemes { default none; div(phi,trazador) Gauss limitedLinear01 1; div(phi,U) Gauss upwind; div(phi,k) Gauss upwind; div(phi,epsilon) Gauss upwind; div((nuEff*dev2(T(grad(U))))) Gauss linear; }
laplacianSchemes { default Gauss linear limited corrected 0.5; }
interpolationSchemes { default linear; }
snGradSchemes { default limited corrected 0.5; }
wallDist { method meshWave; }
""")
    (mezcla / "system/fvSolution").write_text(cab("dictionary", "fvSolution") + """
solvers
{
    "trazador.*" { solver PBiCGStab; preconditioner DILU; tolerance 1e-9; relTol 0; }
    "(p|pFinal|pcorr.*)" { solver GAMG; smoother GaussSeidel; tolerance 1e-7; relTol 0.1; }
    "(U|k|epsilon).*" { solver smoothSolver; smoother symGaussSeidel; tolerance 1e-8; relTol 0.1; }
}
PIMPLE { nOuterCorrectors 1; nCorrectors 1; frozenFlow yes; momentumPredictor no; pRefCell 0; pRefValue 0; }
""")


def correr(cfg, trabajo, salida, calidad="normal"):
    inicio = time.time()
    trabajo, salida = Path(trabajo), Path(salida)
    flujo, mezcla = trabajo / "flujo", trabajo / "mezcla"
    shutil.rmtree(trabajo, ignore_errors=True)
    nucleos = 4 if (os.cpu_count() or 1) >= 4 else 2
    c = generador.armar(cfg, flujo, calidad, nucleos)
    print(f"Re = {c['Re']:.3g}, calidad {calidad}", flush=True)
    foam(flujo, "blockMesh", "log.blockMesh", 600)
    foam(flujo, "snappyHexMesh -overwrite", "log.snappy", 3600)
    foam(flujo, "topoSet", "log.topoSet", 600)
    foam(flujo, "checkMesh", "log.checkMesh", 600)
    foam(flujo, "decomposePar", "log.decompose", 900)
    foam(flujo, paralelo("simpleFoam", nucleos), "log.flujo", 3 * 3600)
    foam(flujo, "reconstructPar -latestTime && postProcess -func writeCellVolumes -latestTime", "log.reconstruct", 900)
    res = analizar.flujo(flujo, c, salida)
    # duración de la mezcla: unas cuantas veces el t95 que predice la correlación con la potencia calculada
    N = c["rpm"] / 60
    t_ref = 5.2 * c["T"] ** 1.5 * c["H"] ** 0.5 / (max(res["Np"], 0.05) ** (1 / 3) * N * c["D"] ** 2)
    duracion = min(max(3 * t_ref, 20), 900)
    dt = max(min(3 / c["rpm"], 0.1), duracion / 5000)
    preparar_mezcla(flujo, mezcla, c, duracion, dt)
    foam(mezcla, "setFields && decomposePar -force", "log.decompose", 900)
    foam(mezcla, paralelo("pimpleFoam", nucleos), "log.mezcla", 2 * 3600)
    foam(mezcla, "reconstructPar -latestTime", "log.reconstruct", 900)
    res.update(analizar.mezcla(mezcla, c, salida))
    res["minutos"] = round((time.time() - inicio) / 60, 1)
    (salida / "resultado.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a not in ("--calidad", "rapida", "normal")]
    calidad = "rapida" if "rapida" in sys.argv else "normal"
    try:
        print(json.dumps(correr(json.loads(Path(args[0]).read_text()), args[1], args[2], calidad), ensure_ascii=False))
    except generador.NoSoportado as e:
        sys.exit(f"NO SOPORTADO: {e}")
