# Correlaciones, fuentes y estado de verificación

> Generado automáticamente desde el catálogo de `index.html` (`node tests/gen_correlaciones.js`). Es el mismo texto que muestra el panel «Fuentes y rangos de validez» de la app.

## Qué significa cada estado

| Estado | Significado |
|---|---|
| **Verificado en fuente secundaria** | Durante el desarrollo el valor o la fórmula se contrastó con una página, curso o documento técnico accesible por web. **No** se contrastó con el artículo o libro original. |
| **Valor típico, NO verificado** | Valor habitual de bibliografía recordado por el autor; confírmelo con el fabricante o la fuente original. |
| **Criterio / aproximación de la app** | No es una correlación publicada: es una decisión de la app (interpolación, escalado, criterio de alerta). La app lo marca como «Aproximación». |
| **Dato del usuario** | Coeficiente que carga el usuario (por ejemplo, del fabricante del agitador). |

Cuando una correlación se usa fuera de su rango, la app muestra **«Estimación fuera de rango»**; cuando no hay correlación, muestra **«Sin correlación disponible»** y no calcula un número.

## Definiciones y geometría

### Número de Reynolds del impulsor (`re`)

- **Fórmula:** `Re = ρ·N·D²/μ`
- **Fuente:** Definición estándar (p. ej. Handbook of Industrial Mixing, Paul, Atiemo-Obeng y Kresta, 2004).
- **Rango de validez:** Laminar Re < 10; transición 10 ≤ Re < 10⁴; turbulento Re ≥ 10⁴ (umbrales usuales en tanques con bafles).
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Potencia, torque, P/V y velocidad de punta (`power`)

- **Fórmula:** `P = Np·ρ·N³·D⁵ · torque = P/(2πN) · P/V · v_punta = π·D·N`
- **Fuente:** Definiciones estándar.
- **Rango de validez:** Potencia total con varios impulsores = suma simple (aproximación).
- **Estado:** Definición

### Volumen del tanque y del líquido (`vol`)

- **Fórmula:** `Cilindro + fondo (plano, semiesférico, cónico, toriesférico DIN 28011: R_corona = D, r_nudillo = 0,1·D); integración numérica de π·r(z)².`
- **Fuente:** Geometría. Contrastada con la librería "fluids" (tests/verificar_ejemplo.py).
- **Rango de validez:** Nivel y altura medidos desde el punto más bajo del fondo. Sin virola recta en el fondo toriesférico.
- **Estado:** Calculado; verificado con cálculo independiente

### Tanque rectangular (`rect`)

- **Fórmula:** `Diámetro equivalente T = 2·√(L·W/π)`
- **Fuente:** Criterio de la app (igual área de sección).
- **Rango de validez:** Sólo para adimensionalizar (D/T, H/T, T/10).
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

## Número de potencia Np (turbulento, bafles completos)

### Np turbulento — Rushton (`np_rushton`)

- **Fórmula:** `Np∞ = 5,5 (6 palas, W/D = 0,2, bafles completos)`
- **Fuente:** Tabla de curso "Agitator Design" (5,5 para D/T 0,25–0,5). Otras fuentes: ≈ 5 (Thermopedia, Re > 10⁵); 5,75 (McCabe–Smith–Harriott/Perry, a partir de Bates et al., 1963).
- **Rango de validez:** D/T 0,25–0,50; Re ≥ 10⁴; 4 bafles estándar. Dispersión publicada: 5,0–5,75.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Np turbulento — PBT 45° (`np_pbt`)

- **Fórmula:** `Np∞ = 1,27 (4 palas, 45°, W/D = 0,2, bafles completos)`
- **Fuente:** McCabe–Smith–Harriott / Perry (a partir de Bates et al., 1963). Otras tablas: 1,37 (curso "Agitator Design"); 6 palas: 1,5–1,63.
- **Rango de validez:** D/T 0,25–0,50; Re ≥ 10⁴.
- **Estado:** Valor típico. Verificación parcial: el valor de 6 palas (1,63) es coherente con 1,27 de 4 palas escalado con nb^0,7; el 1,27 no se vio en fuente primaria.

### Np turbulento — palas planas (paleta) (`np_paddle`)

- **Fórmula:** `Np∞ = 1,8 (2 palas, D/W = 4, bafles)`
- **Fuente:** Tabla de PDHonline K103 (a partir de Rushton et al.).
- **Rango de validez:** D/T habitual 0,5–0,8; rango de datos no verificado.
- **Estado:** Verificado en una sola fuente secundaria

### Np turbulento — hélice marina (`np_marine`)

- **Fórmula:** `Np = 0,32 (paso/D = 1,0) · 0,87 (paso/D = 1,5); interpolación lineal`
- **Fuente:** Constantes de McCabe–Smith–Harriott / Perry (vistas en apuntes de curso). PDHonline: 0,35 (paso = D) y 0,9 (paso = 2D).
- **Rango de validez:** Paso/D 1,0–1,5; 3 palas.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Np turbulento — hidrofoil angosto (`np_hydro`)

- **Fórmula:** `Np(D/T) = 0,33 · 0,32 · 0,29 · 0,27 para D/T = 0,25 · 0,3 · 0,4 · 0,5`
- **Fuente:** Tabla de curso "Agitator Design" (hidrofoil angosto, tipo A310).
- **Rango de validez:** D/T 0,25–0,50; ancho y ángulo de pala no modifican el cálculo.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Np cargado por el usuario (`np_manual`)

- **Fórmula:** `Np = valor ingresado`
- **Fuente:** Dato del fabricante.
- **Rango de validez:** Responsabilidad del usuario.
- **Estado:** Dato del usuario

## Régimen laminar y transición

### Np en régimen laminar (`np_lam`)

- **Fórmula:** `Np = Kp/Re`
- **Fuente:** Forma estándar del régimen viscoso (Handbook of Industrial Mixing).
- **Rango de validez:** Re < ≈10. En laminar los bafles no modifican Np.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Np en transición (`np_trans`)

- **Fórmula:** `Np = [(Kp/Re)⁴ + Np∞⁴]^(1/4)`
- **Fuente:** Interpolación propia de la app.
- **Rango de validez:** 10 ≤ Re < 10⁴. Los Np reales muestran mínimos/máximos locales que esta interpolación no reproduce.
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

### Kp — Rushton (`kp_rushton`)

- **Fórmula:** `Kp = 65`
- **Fuente:** McCabe–Smith–Harriott / Perry (turbina de disco, 6 palas).
- **Rango de validez:** Re < ≈10.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Kp — PBT (`kp_pbt`)

- **Fórmula:** `Kp = 43,2`
- **Fuente:** AIChE CEP (2018), "Consider Hydrofoil Impellers for Laminar-Flow Mixing", que cita valores de la literatura.
- **Rango de validez:** Re < ≈10.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Kp — paleta de 2 palas (`kp_paddle`)

- **Fórmula:** `Kp = 14 + (b/T)·[670·(D/T − 0,6)² + 185]`
- **Fuente:** Nagata (1956), tal como figura en Kato et al. (2012). Escalado de nb: ∝ (nb/2)^(1/3) (Nagata y Yokoyama).
- **Rango de validez:** Ensayos con d/D ≈ 0,3–0,9 y b/D ≈ 0,05–0,2 (rango parcial).
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Kp — hélice marina (`kp_marine`)

- **Fórmula:** `Kp = 41 (paso 1,0) · 55 (paso 1,5)`
- **Fuente:** McCabe–Smith–Harriott / Perry (apuntes de curso).
- **Rango de validez:** Paso/D 1,0–1,5.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Kp — hidrofoil (`kp_hydro`)

- **Fórmula:** `Kp = 27,4`
- **Fuente:** AIChE CEP (2018), "hidrofoil típico".
- **Rango de validez:** Re < ≈10.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Kp — ancla (2 brazos) (`kp_anchor`)

- **Fórmula:** `Kp = 14 + (h/T)·[670·(D/T − 0,6)² + 185]`
- **Fuente:** Fórmula de paletas de Nagata (1956) aplicando el criterio de Kato et al. (2013): el ancla se trata como paleta ancha.
- **Rango de validez:** Extrapolación (h/T ≈ 1 está fuera del rango de la fórmula). Sólo laminar.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo (la extrapolación es criterio de los autores citados)

### Kp — cinta helicoidal (`kp_ribbon`)

- **Fórmula:** `Kp = 82,8·(h/D)·(c/D)^−0,38·(p/D)^−0,35·(w/D)^0,2·nb^0,78; c = (T−D)/2`
- **Fuente:** Rieger et al. (1986), recomendada en el Handbook of Industrial Mixing (Ej. 9-6); fórmula vista en la librería "fluids".
- **Rango de validez:** Régimen laminar. Rango geométrico de validez NO verificado.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo (fórmula); rango sin verificar

### Kp cargado por el usuario (`kp_manual`)

- **Fórmula:** `Kp = valor ingresado`
- **Fuente:** Dato del fabricante.
- **Rango de validez:** Responsabilidad del usuario.
- **Estado:** Dato del usuario

## Correcciones por geometría y bafles (aproximaciones de la app)

### Corrección por modificar las palas (`np_scale`)

- **Fórmula:** `Np ∝ nb^0,7·(W/D)·sen^1,6(θ)`
- **Fuente:** Aproximación de la app. La forma nb^0,7 y sen^1,6θ se inspira en Kato et al. (J. Chem. Eng. Japan, 2009). Contraste: Rushton 3/4/5 palas = 3,4/4,4/5,4 (postmixing.com); PBT 4 vs 6 palas = 1,27 vs 1,63.
- **Rango de validez:** Sólo variaciones moderadas respecto de la geometría de referencia.
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

### Np sin bafles / con bafles parciales (`baf_cota`)

- **Fórmula:** `Sin correlación verificada → cota superior = Np con bafles completos`
- **Fuente:** Cualitativo y verificado: los bafles permiten mayor potencia a igual velocidad (Rushton–Costich–Everett y revisiones); en tanques rectangulares la potencia queda entre la sin bafles y la con bafles completos.
- **Rango de validez:** La potencia real es MENOR que la cota. Cargue "Np sin bafles" o el dato del fabricante.
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

### Interpolación por área de bafles (`baf_interp`)

- **Fórmula:** `Np = Np_sin + f·(Np_con − Np_sin); f = n·w·cobertura/(4·T/10)`
- **Fuente:** Supuesto de la app (la bibliografía usa formas no lineales).
- **Rango de validez:** Requiere Np sin bafles cargado por el usuario.
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

## Bombeo y mezcla

### Número de bombeo Nq (caudal primario del impulsor) (`nq`)

- **Fórmula:** `Q = Nq·N·D³. Rushton 0,72; PBT y hidrofoil: tabla vs D/T; hélice 0,5`
- **Fuente:** Tablas de curso "Agitator Design" (Rushton 0,72; PBT 0,88–0,60; hidrofoil angosto 0,57–0,51 para D/T 0,25–0,5). Hélice 0,5: PDHonline K103 (valor de diseño típico).
- **Rango de validez:** Régimen turbulento, D/T 0,25–0,50. Es el caudal primario de descarga; la circulación total es mayor.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### Nq cargado por el usuario (`nq_manual`)

- **Fórmula:** `Nq = valor ingresado`
- **Fuente:** Dato del fabricante.
- **Rango de validez:** Responsabilidad del usuario.
- **Estado:** Dato del usuario

### Tiempo de mezcla al 95 % (`tmix`)

- **Fórmula:** `t95 = 5,2·T^1,5·H^0,5/(Np^(1/3)·N·D²); t(h) = t95·ln(1−h)/ln(0,05)`
- **Fuente:** Grenville y Nienow (2004), "Blending of Miscible Liquids", Handbook of Industrial Mixing: N·θ95 = 5,2·Np^(−1/3)·(T/D)² para H = T (desvío ±10 %), con Np = P/(ρ·N³·D⁵) adimensional en SI. La misma forma figura en Fořt y Jirout (2011), Chem. Process Eng. 32(4), 311–319. El factor (H/T)^0,5 es la extensión indicada en el pedido. Ojo: la función agitator_time_homogeneous de la librería "fluids" multiplica P por g internamente y da tiempos g^(1/3) = 2,14 veces menores si se le pasa P en W.
- **Rango de validez:** Turbulento: Np^(1/3)·Re ≥ 6370; un impulsor; tanque con bafles estándar; líquido monofásico; H ≈ T.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

## Sólidos y gas

### Velocidad mínima de suspensión (`zw`)

- **Fórmula:** `N_js = S·ν^0,1·dp^0,2·(g·Δρ/ρ_L)^0,45·X^0,13/D^0,85 (X = 100·masa sólido/masa líquido)`
- **Fuente:** Zwietering (1958), Chem. Eng. Sci. 8, 244. S (turbina de disco 6 palas, D/W = 5, C = T/4): 4,1 para T/D = 2 y 7,5 para T/D = 3.
- **Rango de validez:** Partículas finas (≈ 0,1–1 mm), líquidos de baja viscosidad, un impulsor. El exponente 0,13 de X sólo está respaldado hasta ≈ 2 % (CERD 92, 2014). S depende de la geometría exacta: sólo hay valores verificados para Rushton.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo (fórmula y 2 valores de S)

### Potencia con gas (`gas_pg`)

- **Fórmula:** `Pg = C·(P₀²·N·D³/Q^0,56)^0,459 (SI); C = 0,783 (1 impulsor), 1,224 (2)`
- **Fuente:** Michel y Miller (1962), AIChE J. 8, 262. Constantes según BioProcess International (2025) y bioprocesstools.com.
- **Rango de validez:** Turbinas de disco, D/T ≤ 0,47, tanques ≤ 0,46 m en los datos originales. Menos fiable para flujo axial y a caudales muy bajos.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

### kLa (`kla`)

- **Fórmula:** `kLa = a·(Pg/V)^b·vs^c; coalescente (agua): a = 0,026, b = 0,4, c = 0,5; no coalescente: a = 0,002, b = 0,7, c = 0,2`
- **Fuente:** Van't Riet (1979), Ind. Eng. Chem. Process Des. Dev. 18, 357.
- **Rango de validez:** Líquidos no viscosos. Rango citado: V ≤ 2,6 m³, Pg/V ≈ 500–10 000 W/m³, vs ≈ 0,002–0,04 m/s.
- **Estado:** Coeficientes del caso coalescente verificados en fuente secundaria (BioSTEAM). El caso no coalescente y los rangos son valores de bibliografía NO verificados contra el original.

### Inundación del impulsor (Rushton) (`flood`)

- **Fórmula:** `Fl_G = Q/(N·D³) > 30·Fr·(D/T)^3,5 ⇒ inundado`
- **Fuente:** Nienow et al. (1985), según Thermopedia (Gas–liquid contacting in stirred vessels).
- **Rango de validez:** Turbinas Rushton.
- **Estado:** Verificado en fuente secundaria (web) durante el desarrollo

## Motor

### Potencia de motor sugerida (`motor`)

- **Fórmula:** `P_motor = P_eje·(1 + margen)/η; se redondea a la serie normalizada`
- **Fuente:** Criterio de diseño de la app; eficiencia y margen editables. La serie (0,18–630 kW) es una lista típica tipo IEC.
- **Rango de validez:** Verifique el arranque, la reducción y el servicio con el fabricante.
- **Estado:** Criterio/aproximación de la app (no es una correlación publicada)

## Referencias citadas

- Paul, E. L., Atiemo-Obeng, V. A. y Kresta, S. M. (eds.) (2004). *Handbook of Industrial Mixing: Science and Practice*. Wiley. Cap. 9: Grenville y Nienow, «Blending of Miscible Liquids».
- Fořt, I. y Jirout, T. (2011). *Chem. Process Eng.* 32(4), 311–319 (cita la correlación de Grenville et al. con Po estándar).
- Zwietering, Th. N. (1958). Suspending of solid particles in liquid by agitators. *Chem. Eng. Sci.* 8, 244.
- Michel, B. J. y Miller, S. A. (1962). Power requirements of gas–liquid agitated systems. *AIChE J.* 8, 262.
- Van't Riet, K. (1979). Review of measuring methods and results in nonviscous gas–liquid mass transfer in stirred vessels. *Ind. Eng. Chem. Process Des. Dev.* 18, 357.
- Nagata, S. (1956), fórmula de paletas, tal como figura en Kato et al. (2012, 2013).
- Rieger et al. (1986), Kp de cinta helicoidal, recomendada en el Handbook of Industrial Mixing y programada en la librería *fluids*.
- McCabe, W. L., Smith, J. C. y Harriott, P., *Unit Operations of Chemical Engineering*, y Perry, *Chemical Engineers' Handbook*: Np y Kp típicos (a partir de Bates et al., 1963), vistos en apuntes de curso.
- Nienow et al. (1985), inundación de turbinas Rushton, según Thermopedia («Gas–liquid contacting in stirred vessels»).
- DIN 28011: fondos toriesféricos (Klöpper).

> Las referencias están escritas como las citan las fuentes secundarias consultadas; no se revisaron los originales, así que los datos finos (páginas, ediciones) pueden requerir confirmación.
