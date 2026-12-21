#!/usr/bin/env python3
"""Contraste INDEPENDIENTE del motor de index.html con la librería de Python `fluids`.

  pip install fluids
  python3 tests/verificar_ejemplo.py

1) Ejemplo de apertura: Reynolds, potencia, torque, velocidad de punta, volumen y tiempo de mezcla
   (95 %, 99 %, 99,9 %). Las fórmulas se evalúan con `fluids` y con aritmética directa, SIN usar el motor.
2) Volúmenes de los cuatro fondos (plano, semiesférico, cónico, toriesférico DIN 28011) a varios niveles.
Sale con código distinto de cero si alguna diferencia supera la tolerancia.
"""
import json, math, os, subprocess, sys

try:
    import fluids
    from fluids.geometry import TANK
except ImportError:
    sys.exit('Falta la librería: pip install fluids')

HERE = os.path.dirname(os.path.abspath(__file__))
app = json.loads(subprocess.check_output(['node', os.path.join(HERE, 'dump_engine.js')]))
ex, bad = app['example'], 0

def fila(nombre, valor_app, valor_ref, tol):
    global bad
    dif = abs(valor_app - valor_ref) / abs(valor_ref)
    ok = dif <= tol
    bad += 0 if ok else 1
    print(f"{nombre:<34}{valor_app:>16.6g}{valor_ref:>16.6g}{dif:>12.2e}  {'OK' if ok else 'FALLA'}")

rho, mu, T, H, D, N, Np = ex['rho'], ex['mu'], ex['T'], ex['H'], ex['D'], ex['rpm'] / 60, ex['Np']
P = Np * rho * N**3 * D**5                       # potencia, W (aritmética directa)
print('Ejemplo de apertura: T = 2 m, H = 2 m, agua 20 °C, PBT 4 palas 45°, D = 0,67 m, 90 rpm')
print(f"{'variable':<34}{'esta app':>16}{'independiente':>16}{'dif. rel.':>12}")
fila('Reynolds', ex['Re'], fluids.Reynolds(V=N * D, D=D, rho=rho, mu=mu), 1e-12)
fila('Potencia [W]', ex['P'], P, 1e-12)
fila('Torque [N·m]', ex['torque'], P / (2 * math.pi * N), 1e-12)
fila('Velocidad de punta [m/s]', ex['tip'], math.pi * D * N, 1e-12)
fila('Volumen del líquido [m³]', ex['V'], math.pi / 4 * T**2 * H, 1e-12)
# NOTA: fluids.agitator_time_homogeneous calcula Np = P*g/(rho*N^3*D^5), es decir, multiplica la potencia por g
# (resabio de unidades gravitacionales). La definición estándar en SI, usada por Grenville y Nienow (Handbook of
# Industrial Mixing, 2004) y por Fort y Jirout (Chem. Process Eng. 32(4), 2011), es Np = P/(rho*N^3*D^5).
# Si se le pasa P en W a esa función da tiempos g**(1/3) = 2,14 veces menores. Para contrastar con la definición
# estándar se le pasa P/g, que anula el factor interno.
from fluids.constants import g
for h, clave in ((0.95, 't95'), (0.99, 't99'), (0.999, 't999')):
    t_ref = fluids.agitator_time_homogeneous(N=N, P=P / g, T=T, H=H, mu=mu, rho=rho, D=D, homogeneity=h)
    fila(f'Tiempo de mezcla {h*100:g} % [s]', ex[clave], t_ref, 1e-9)
# Fórmula del pedido, aritmética directa: 5,2·T^1,5·H^0,5 / (Np^(1/3)·N·D²)
t95_directo = 5.2 * T**1.5 * H**0.5 / (Np ** (1 / 3) * N * D**2)
fila('t95 por la fórmula del pedido [s]', ex['t95'], t95_directo, 1e-12)

print('\nVolúmenes de fondos (T = 2 m, altura total 3 m) vs fluids.geometry.TANK')
for v in app['volumes']:
    b, T0 = v['bottom'], 2.0
    if b == 'flat':   t = TANK(D=T0, L=3.0, horizontal=False)
    elif b == 'hemi': t = TANK(D=T0, L=2.0, horizontal=False, sideA='spherical', sideA_a=1.0)
    elif b == 'cone': t = TANK(D=T0, L=2.0, horizontal=False, sideA='conical', sideA_a=1.0)      # cono de 45°
    else:             t = TANK(D=T0, L=3.0 - v['hb'], horizontal=False, sideA='torispherical', sideA_f=1.0, sideA_k=0.1)
    fila(f'  {b}: volumen total [m³]', v['Vtot'], t.V_total, 5e-6)
    for h, V in v['levels']:
        fila(f'  {b}: V(h = {h} m) [m³]', V, t.V_from_h(h), 5e-6)

print('\nRESULTADO:', 'todo coincide' if not bad else f'{bad} diferencias fuera de tolerancia')
sys.exit(1 if bad else 0)
