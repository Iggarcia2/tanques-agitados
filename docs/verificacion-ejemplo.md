# Verificación del ejemplo de apertura

**Caso:** tanque cilíndrico T = 2 m, nivel H = 2 m, agua a 20 °C (ρ = 998,2 kg/m³, μ = 1,002 mPa·s), 4 bafles estándar (ancho T/10), turbina PBT de 4 palas a 45°, D = 0,67 m, 90 rpm, un impulsor, sin sólidos ni gas.

La comparación se reproduce con:

```bash
python3 tests/verificar_ejemplo.py     # requiere: pip install fluids
```

El script ejecuta el motor de la app en Node, y compara cada valor con un cálculo escrito aparte en Python (fórmulas directas y la librería [`fluids`](https://github.com/CalebBell/fluids)).

## Resultados del ejemplo

| Variable | Esta app | Independiente | Dif. relativa |
|---|---:|---:|---:|
| Reynolds del impulsor | 670 796 | 670 796 | 0 |
| Potencia [W] | 577,656 | 577,656 | 0 |
| Torque [N·m] | 61,2912 | 61,2912 | 0 |
| Velocidad de punta [m/s] | 3,1573 | 3,1573 | 0 |
| Volumen del líquido [m³] | 6,28319 | 6,28319 | 0 |
| Tiempo de mezcla 95 % [s] | 28,5247 | 28,5247 | 2,5·10⁻¹⁶ |
| Tiempo de mezcla 99 % [s] | 43,8494 | 43,8494 | 1,6·10⁻¹⁶ |
| Tiempo de mezcla 99,9 % [s] | 65,7741 | 65,7741 | 0 |

Valores adicionales que muestra la app para este caso: Np = 1,27 (PBT 45°, turbulento, bafles completos), Nq = 0,758, caudal de bombeo 0,342 m³/s, motor sugerido 0,77 kW → **1,1 kW** (η = 0,9, margen 20 %, serie estándar). Sin alertas.

> **Qué verifica y qué no.** La comparación confirma que el código implementa bien las fórmulas (Re, P = Np·ρ·N³·D⁵, torque, tiempos de mezcla, volúmenes). **No** valida las correlaciones empíricas en sí (por ejemplo Np = 1,27): esos valores salen de la bibliografía y su estado de verificación está en [`correlaciones.md`](correlaciones.md).

## Una diferencia con `fluids` que conviene conocer

`fluids.agitator_time_homogeneous` calcula `Np = P·g/ρ/N³/D⁵`, es decir, multiplica la potencia en watts por *g*. Con la definición estándar en SI, `Np = P/(ρ·N³·D⁵)` (la usada por Grenville y Nienow, y por Fořt y Jirout 2011), ese factor extra acorta el tiempo en *g*^(1/3) ≈ 2,14 veces. Para este ejemplo, la función de `fluids` devuelve 13,33 s con `P` en watts, frente a los 28,52 s de la app. Pasándole `P/g` se obtiene exactamente 28,5247 s, que es lo que hace `tests/verificar_ejemplo.py`. La app usa la definición estándar.

## Volúmenes de los cuatro fondos

Contra `fluids.geometry.TANK` (T = 2 m, altura total 3 m, siete niveles por fondo, alturas medidas desde el punto más bajo). Diferencia relativa máxima por fondo:

| Fondo | Volumen total [m³] | Dif. rel. máx. |
|---|---:|---:|
| Plano | 9,42478 | 0 |
| Semiesférico | 8,37758 | 2,7·10⁻⁷ |
| Cónico | 7,33038 | 6,9·10⁻⁷ |
| Toriesférico (DIN 28011) | 8,99899 | 1,9·10⁻⁷ |

Las diferencias del orden de 10⁻⁷ vienen de la integración numérica del perfil del fondo.
