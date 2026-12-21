/* Vuelca resultados del motor de index.html (script#core) en JSON, para el contraste independiente en Python. */
const fs = require('fs'), vm = require('vm'), path = require('path');
function loadCore(file) {
  const html = fs.readFileSync(file || path.join(__dirname, '..', 'index.html'), 'utf8');
  const m = html.match(/<script id="core">([\s\S]*?)<\/script>/);
  if (!m) throw new Error('No se encontró <script id="core"> en index.html');
  const ctx = { console }; ctx.globalThis = ctx; vm.createContext(ctx); vm.runInContext(m[1], ctx, { filename: 'core' });
  return ctx.MixCore;
}
module.exports = { loadCore };
if (require.main === module) {
  const M = loadCore(), out = { volumes: [], example: null };
  /* volúmenes: tanque de T = 2 m, altura total 3 m, niveles variados, todos los fondos */
  for (const bottom of ['flat', 'hemi', 'cone', 'tori']) {
    const tk = { shape: 'cyl', T: 2, L: 2, W: 2, bottom, coneAngle: 45, Ht: 3, H: 2 }, g = M.tankGeom(tk);
    out.volumes.push({ bottom, hb: g.hb, Vtot: g.Vtot, levels: [0.1, 0.25, 0.5, 0.8, 1.2, 2, 3].map(h => [h, g.Vof(h)]) });
  }
  const cfg = M.defaultConfig(), r = M.compute(cfg);
  out.example = { rho: cfg.fluid.rho, mu: cfg.fluid.mu, T: cfg.tank.T, H: cfg.tank.H, D: cfg.imp.D, rpm: cfg.imp.rpm, Np: r.Np.v, Re: r.Re.v, P: r.P.v, torque: r.torque.v, tip: r.tip.v, V: r.V,
    t95: r.mix.t95, t99: r.mix.t99, t999: r.mix.t999 };
  console.log(JSON.stringify(out));
}
