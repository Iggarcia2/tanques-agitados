# Tanques agitados — predimensionamiento interactivo

Aplicación web en español, en **un solo archivo HTML** (sin dependencias, sin internet, sin instalación), para diseñar y evaluar tanques agitados. Funciona en computadora y celular. Cada cambio actualiza al instante el dibujo a escala y los resultados.

![Vista de escritorio](docs/img/app.png)

<img src="docs/img/movil.png" alt="Vista en celular" width="260">

> **Herramienta de predimensionamiento.** Los resultados son estimaciones con correlaciones de bibliografía y **no reemplazan la verificación del fabricante ni de un especialista**. Cada resultado muestra su fuente y su rango de validez.

## Simulación realista (CFD)

La pestaña «Simulación» lanza GitHub Actions (`.github/workflows/simulacion.yml`), que corre OpenFOAM
y publica el resultado en la rama `resultados`, de donde lo lee la app. **Las medidas y los resultados
quedan públicos.** Sólo puede lanzarlo quien tenga permiso de escritura en el repositorio.

Para lanzar sin salir de la página se necesita, una sola vez, una clave personal de GitHub
(*fine-grained*) limitada a este repositorio con el permiso «Actions: Read and write». Queda guardada
en el navegador. Sin clave, la app abre un issue ya completado para confirmarlo en GitHub (sólo corre
si lo abre el dueño).

- Alcance: cilindro (fondo plano, cónico, semiesférico o toriesférico) o tanque rectangular; Rushton,
  palas inclinadas o paleta; con o sin bafles; un solo líquido.
- Método: flujo estacionario con referencia rotante (MRF), turbulencia k-ε realizable, superficie plana
  sin fricción; la mezcla transporta un trazador sobre ese flujo congelado.
- Contraste (calidad rápida, tanque de ejemplo de 2 m): palas inclinadas Np 1,21 frente a 1,27 de
  bibliografía (−5 %); Rushton Np 4,3 frente a 5,5 (−21 %). El tiempo de mezcla dio 46 s frente a 28,5 s
  de la correlación. Es un modelo para comparar alternativas, no reemplaza un ensayo.
- Correr a mano (requiere Docker, numpy y matplotlib):
  `python3 cfd/correr.py configuracion.json /tmp/trabajo /tmp/salida rapida`

Cada simulación terminada se puede **descargar en PDF** (datos, resultados, imágenes y gráfica de
mezcla) y **borrar** de la lista (pide la clave; la historia de la rama `resultados` la conserva).

## Uso rápido

- **Local:** descargá `index.html` y abrilo con el navegador. No necesita servidor.
- **En línea:** [iggarcia2.github.io/tanques-agitados](https://iggarcia2.github.io/tanques-agitados/) (GitHub Pages).

## Qué hace

**Pantalla.** Modo oscuro. Si hay resultados fuera de rango, «Corregir todo» muestra qué datos de diseño cambia (tipo de agitador, forma del tanque, bafles, diámetro, altura, rpm), qué no puede resolver, y se puede deshacer; cada nota de cálculo aparece una sola vez. La tinta (simulación de mezcla) está junto al dibujo y las líneas de flujo se animan. Los datos principales quedan a la vista y los detalles en «Avanzado». El contenido se reparte en las pestañas Diseño, Mezcla, Optimizar, Comparar y Fuentes; la barra superior muestra siempre los resultados clave.

**Tanque.** Cilíndrico vertical o rectangular. Fondo plano, toriesférico (DIN 28011), semiesférico o cónico con ángulo editable. El volumen se calcula con la geometría, fondo incluido.

**Bafles.** Activables, de 0 a 8, con largo, ancho, separación a la pared y distancia al fondo. El botón «Medidas estándar» pone 4 bafles de ancho T/10.

**Agitador.** Rushton, palas inclinadas (PBT), palas planas, hélice marina, hidrofoil, ancla y cinta helicoidal. De 1 a 4 impulsores con separación, distancia al fondo, rpm y sentido de giro. Diámetro y largo de pala se mantienen coherentes.

**Fluido.** Densidad y viscosidad editables, con preajustes (agua, aceite, glicerina, jarabe) y su temperatura. Sólidos y gas opcionales.

**Dibujo.** Vista lateral (corte) y vista superior, a escala y con cotas. Agitador animado (con pausa) y patrón de flujo esquemático, no CFD.

**Resultados.** Re y régimen, número de potencia Np (por tipo, Re y bafles), potencia, torque, P/V, velocidad de punta, caudal de bombeo, recirculaciones por minuto, tiempo de mezcla al 95 %, velocidad de suspensión de Zwietering, kLa de Van't Riet con la caída de potencia por aireación, y potencia de motor sugerida con eficiencia y margen editables. Gráfico de potencia contra rpm con el punto actual.

**Simulación de mezcla.** Botón «Inyectar colorante»: se hace clic en la vista lateral para elegir el punto de inyección. Mapa de color con escala, curva de homogeneidad y tiempos t95, t99 y «mezclado completo (99,9 %)». Es una **visualización aproximada, no CFD**: campo de velocidades simplificado según el agitador más difusión turbulenta, con la masa del trazador conservada y la escala de tiempo calibrada para llegar al 95 % en el t95 de la correlación. Sin correlación válida no muestra tiempos absolutos.

**Rigor.** Cada correlación indica su fuente y su rango. Np, Kp y Nq se pueden editar. Fuera de rango la app dice «Estimación fuera de rango», y sin correlación dice «Sin correlación disponible», en vez de dar un número sin aviso. Las modificaciones de palas o bafles se marcan como aproximaciones.

**Alertas.** Choques entre piezas, impulsor fuera del líquido, riesgo de vórtice sin bafles, bafles innecesarios con viscosidad alta, D/T fuera del rango usual, entre otras.

**Buscar el mejor agitador.** Con el tanque, los bafles y el fluido definidos, prueba tipos, cantidad de palas, ángulo o paso y diámetros (un solo impulsor), a igual t95, potencia o rpm, y muestra una tabla ordenable con un botón «Aplicar». Compara como líquido solo. Con la correlación de mezcla usada, a igual potencia el t95 depende del diámetro y no del tipo; el tipo cambia las rpm y el torque.

**Funciones.** Guardar y comparar dos configuraciones (con minidibujos), deshacer y rehacer, restablecer el ejemplo, copiar un resumen de texto, exportar e importar la configuración en JSON. Se recuerda la última configuración en el navegador.

## Ejemplo de apertura

Tanque de 2 m de diámetro, 2 m de líquido, agua a 20 °C, 4 bafles estándar, PBT de 4 palas a 45°, D = 0,67 m, 90 rpm.

| Variable | Resultado |
|---|---:|
| Reynolds | 670 796 (turbulento) |
| Np (PBT 45°, turbulento) | 1,27 |
| Potencia en el eje | 577,7 W |
| Torque | 61,29 N·m |
| Velocidad de punta | 3,157 m/s |
| t95 / t99 / t99,9 | 28,5 s / 43,8 s / 65,8 s |
| Motor sugerido | 1,1 kW |

Se contrastó con un cálculo independiente (ver [docs/verificacion-ejemplo.md](docs/verificacion-ejemplo.md)).

Supuestos del ejemplo que no estaban en el pedido: altura total del tanque 2,5 m, fondo plano, distancia del impulsor al fondo C = T/3.

## Estructura del repositorio

```
index.html                    La app completa (HTML + CSS + JS en un solo archivo)
favicon.svg                   Ícono de la pestaña (y apple-touch-icon.png para accesos directos)
tests/run.js                  143 comprobaciones del motor, la simulación y la interfaz (Node, sin dependencias)
tests/dump_engine.js          Carga el motor desde index.html para las pruebas
tests/verificar_ejemplo.py    Contraste independiente con la librería fluids
tests/gen_correlaciones.js    Genera docs/correlaciones.md desde el catálogo de la app
docs/correlaciones.md         Cada correlación: fórmula, fuente, rango y estado de verificación
docs/verificacion-ejemplo.md  Resultados del contraste del ejemplo y de los volúmenes
.github/workflows/ci.yml      Pruebas en cada push y pull request
.github/workflows/pages.yml   Publicación en GitHub Pages
```

## Pruebas

```bash
npm test            # 143 comprobaciones, sólo requiere Node 18 o superior
npm run test:py     # contraste con fluids: pip install fluids
npm run docs        # regenera docs/correlaciones.md
```

El motor de cálculo vive dentro de `index.html` (`<script id="core">`, sin acceso al DOM). Las pruebas lo extraen y lo ejecutan en Node, así que prueban el mismo código que corre en el navegador.

## Publicar en GitHub

```bash
git init -b main
git add .
git commit -m "Tanques agitados: versión inicial"
git remote add origin https://github.com/Iggarcia2/tanques-agitados.git
git push -u origin main
```

Luego, en el repositorio: **Settings → Pages → Build and deployment → Source: GitHub Actions**. El flujo `pages.yml` corre las pruebas y publica `index.html` y sus íconos en cada push a `main`.

## Límites conocidos

- Es un predimensionamiento: una sola fase líquida bien mezclada como caso base. Sólidos y gas son estimaciones aparte.
- **Tiempo de mezcla:** la correlación de Grenville y Nienow vale con un impulsor, tanque cilíndrico con bafles completos, líquido monofásico y Np^(1/3)·Re ≥ 6370. Fuera de eso la app avisa y no da tiempos.
- **Ancla y cinta helicoidal:** sólo hay correlación laminar (Kp). No hay Np turbulento, y la app lo indica.
- **Zwietering:** el parámetro S está verificado sólo para la Rushton de 6 palas. Para otros agitadores la app pide que cargues S.
- **kLa en sistemas no coalescentes** y **Np sin bafles completos** son valores de bibliografía **no verificados** en fuente secundaria. La app los marca.
- La simulación del colorante es 2D, esquemática y calibrada sólo en el 95 %. Los tiempos al 99 % y 99,9 % salen de la fórmula t = t95·ln(1−h)/ln(0,05), no de la simulación.
- Los datos de proveedor (curvas de potencia reales de un agitador comercial) no están incluidos. Cargalos como Np/Kp/Nq editables.

El detalle de cada correlación está en [docs/correlaciones.md](docs/correlaciones.md).

## Licencia

MIT. Ver [LICENSE](LICENSE).
