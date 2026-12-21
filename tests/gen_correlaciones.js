/* Genera docs/correlaciones.md desde el catálogo M.SOURCES de index.html (misma fuente que el panel "Fuentes y rangos").
   Uso: node tests/gen_correlaciones.js */
const fs = require('fs'), path = require('path');
const { loadCore } = require('./dump_engine.js');
const M = loadCore(), S = M.SOURCES;
const grupos = [
  ['Definiciones y geometría', ['re', 'power', 'vol', 'rect']],
  ['Número de potencia Np (turbulento, bafles completos)', ['np_rushton', 'np_pbt', 'np_paddle', 'np_marine', 'np_hydro', 'np_manual']],
  ['Régimen laminar y transición', ['np_lam', 'np_trans', 'kp_rushton', 'kp_pbt', 'kp_paddle', 'kp_marine', 'kp_hydro', 'kp_anchor', 'kp_ribbon', 'kp_manual']],
  ['Correcciones por geometría y bafles (aproximaciones de la app)', ['np_scale', 'baf_cota', 'baf_interp']],
  ['Bombeo y mezcla', ['nq', 'nq_manual', 'tmix']],
  ['Sólidos y gas', ['zw', 'gas_pg', 'kla', 'flood']],
  ['Motor', ['motor']]
];
const usados = new Set(); let md = '# Correlaciones, fuentes y estado de verificación\n\n' +
  '> Generado automáticamente desde el catálogo de `index.html` (`node tests/gen_correlaciones.js`). Es el mismo texto que muestra el panel «Fuentes y rangos de validez» de la app.\n\n' +
  '## Qué significa cada estado\n\n' +
  '| Estado | Significado |\n|---|---|\n' +
  '| **Verificado en fuente secundaria** | Durante el desarrollo el valor o la fórmula se contrastó con una página, curso o documento técnico accesible por web. **No** se contrastó con el artículo o libro original. |\n' +
  '| **Valor típico, NO verificado** | Valor habitual de bibliografía recordado por el autor; confírmelo con el fabricante o la fuente original. |\n' +
  '| **Criterio / aproximación de la app** | No es una correlación publicada: es una decisión de la app (interpolación, escalado, criterio de alerta). La app lo marca como «Aproximación». |\n' +
  '| **Dato del usuario** | Coeficiente que carga el usuario (por ejemplo, del fabricante del agitador). |\n\n' +
  'Cuando una correlación se usa fuera de su rango, la app muestra **«Estimación fuera de rango»**; cuando no hay correlación, muestra **«Sin correlación disponible»** y no calcula un número.\n\n';
for (const [titulo, claves] of grupos) {
  md += '## ' + titulo + '\n\n';
  for (const k of claves) { const s = S[k]; if (!s) continue; usados.add(k);
    md += '### ' + s.n + ' (`' + k + '`)\n\n- **Fórmula:** `' + s.f + '`\n- **Fuente:** ' + s.s + '\n- **Rango de validez:** ' + s.r + '\n- **Estado:** ' + s.v + '\n\n'; }
}
const faltan = Object.keys(S).filter(k => !usados.has(k)); if (faltan.length) throw new Error('Entradas del catálogo sin grupo: ' + faltan.join(', '));
md += '## Referencias citadas\n\n' +
  '- Paul, E. L., Atiemo-Obeng, V. A. y Kresta, S. M. (eds.) (2004). *Handbook of Industrial Mixing: Science and Practice*. Wiley. Cap. 9: Grenville y Nienow, «Blending of Miscible Liquids».\n' +
  '- Fořt, I. y Jirout, T. (2011). *Chem. Process Eng.* 32(4), 311–319 (cita la correlación de Grenville et al. con Po estándar).\n' +
  '- Zwietering, Th. N. (1958). Suspending of solid particles in liquid by agitators. *Chem. Eng. Sci.* 8, 244.\n' +
  '- Michel, B. J. y Miller, S. A. (1962). Power requirements of gas–liquid agitated systems. *AIChE J.* 8, 262.\n' +
  "- Van't Riet, K. (1979). Review of measuring methods and results in nonviscous gas–liquid mass transfer in stirred vessels. *Ind. Eng. Chem. Process Des. Dev.* 18, 357.\n" +
  '- Nagata, S. (1956), fórmula de paletas, tal como figura en Kato et al. (2012, 2013).\n' +
  '- Rieger et al. (1986), Kp de cinta helicoidal, recomendada en el Handbook of Industrial Mixing y programada en la librería *fluids*.\n' +
  '- McCabe, W. L., Smith, J. C. y Harriott, P., *Unit Operations of Chemical Engineering*, y Perry, *Chemical Engineers\' Handbook*: Np y Kp típicos (a partir de Bates et al., 1963), vistos en apuntes de curso.\n' +
  '- Nienow et al. (1985), inundación de turbinas Rushton, según Thermopedia («Gas–liquid contacting in stirred vessels»).\n' +
  '- DIN 28011: fondos toriesféricos (Klöpper).\n\n' +
  '> Las referencias están escritas como las citan las fuentes secundarias consultadas; no se revisaron los originales, así que los datos finos (páginas, ediciones) pueden requerir confirmación.\n';
fs.writeFileSync(path.join(__dirname, '..', 'docs', 'correlaciones.md'), md); console.log('docs/correlaciones.md escrito (' + Object.keys(S).length + ' entradas)');
