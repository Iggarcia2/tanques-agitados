/* Pruebas del motor de index.html (sin dependencias). Uso: node tests/run.js  (o: npm test) */
const fs = require('fs'), path = require('path');
const { loadCore } = require('./dump_engine.js');
const M = loadCore(), html = fs.readFileSync(path.join(__dirname, '..', 'index.html'), 'utf8');
let pass = 0, fail = 0;
const ok = (c, msg) => { if (c) pass++; else { fail++; console.log('  ✖ ' + msg); } };
const near = (a, b, tol, msg) => ok(a != null && isFinite(a) && Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), msg + ' (obtenido ' + a + ', esperado ' + b + ')');
const sec = t => console.log('· ' + t);
const mk = f => { const c = M.defaultConfig(); f && f(c); return c; };
const setType = (c, t) => { const T = M.tankGeom(c.tank).Teq, D = Math.round(M.DT_DEFAULT[t] * T * 1e3) / 1e3; Object.assign(c.imp, M.impDefaults(t, D, T, c.tank.H), { type: t, D, spacing: D }); };

sec('Ejemplo de apertura (cálculo directo, sin el motor)');
{
  const rho = 998.2, mu = 0.001002, N = 1.5, D = 0.67, T = 2, H = 2, Np = 1.27, r = M.compute(M.defaultConfig());
  near(r.Re.v, rho * N * D * D / mu, 1e-12, 'Re');
  near(r.P.v, Np * rho * N ** 3 * D ** 5, 1e-12, 'P');
  near(r.torque.v, r.P.v / (2 * Math.PI * N), 1e-12, 'torque');
  near(r.tip.v, Math.PI * D * N, 1e-12, 'velocidad de punta');
  near(r.V, Math.PI * 1 * 2, 1e-12, 'volumen');
  near(r.PV.v, r.P.v / r.V, 1e-12, 'P/V');
  const nq = 0.80 + (D / T - 0.30) / 0.10 * (0.68 - 0.80); near(r.Nq.v, nq, 1e-12, 'Nq interpolado');
  near(r.Q.v, nq * N * D ** 3, 1e-12, 'Q'); near(r.turn.v, r.Q.v * 60 / r.V, 1e-12, 'renovaciones/min');
  const t95 = 5.2 * T ** 1.5 * H ** 0.5 / (Math.cbrt(Np) * N * D * D);
  near(r.mix.t95, t95, 1e-12, 't95'); near(r.mix.t99, t95 * Math.log(0.01) / Math.log(0.05), 1e-12, 't99'); near(r.mix.t999, t95 * Math.log(0.001) / Math.log(0.05), 1e-12, 't99,9');
  near(r.motor.Pm, r.P.v * 1.2 / 0.9, 1e-12, 'motor'); ok(r.motor.std === 1.1, 'motor normalizado 1,1 kW');
  ok(r.regime === 'turb' && r.Np.st === 'ok' && r.mix.st === 'ok', 'régimen turbulento, estados ok'); ok(r.alerts.length === 0, 'sin alertas en el ejemplo');
}

sec('Volúmenes por tipo de fondo (fórmulas cerradas)');
{
  const V = (bottom, ang) => M.tankGeom({ shape: 'cyl', T: 2, L: 2, W: 2, bottom, coneAngle: ang || 45, Ht: 3, H: 2 });
  near(V('flat').Vtot, Math.PI * 3, 1e-12, 'plano');
  near(V('hemi').Vtot, 2 / 3 * Math.PI + Math.PI * 2, 1e-6, 'semiesférico = 2/3·π·R³ + cilindro');
  near(V('cone', 45).Vtot, Math.PI / 3 * 1 * 1 + Math.PI * 2, 1e-6, 'cónico 45°');
  near(V('cone', 60).hb, Math.tan(Math.PI / 3), 1e-12, 'altura del cono 60°');
  const t = V('tori');   // la comparación con fluids está en tests/verificar_ejemplo.py
  near(t.hb, 2 - Math.sqrt(1.8 ** 2 - 0.8 ** 2), 1e-12, 'altura del fondo DIN 28011 = Rc − √((Rc−rk)² − (R−rk)²)');
  let prev = 0, mono = true; for (let h = 0; h <= 3; h += 0.05) { const v = t.Vof(h); if (v < prev - 1e-12) mono = false; prev = v; } ok(mono, 'V(h) creciente en el toriesférico');
  const rr = M.tankGeom({ shape: 'rect', T: 2, L: 3, W: 2, bottom: 'flat', coneAngle: 45, Ht: 3, H: 2 }); near(rr.Vof(2), 12, 1e-12, 'rectangular'); near(rr.Teq, 2 * Math.sqrt(6 / Math.PI), 1e-12, 'diámetro equivalente');
}

sec('Np(Re): continuidad y regímenes');
{
  const c = M.defaultConfig(), res = M.compute(c); let maxJump = 0, prev = null;
  for (let lg = -1; lg <= 6; lg += 0.02) { const N = Math.pow(10, lg) * c.fluid.mu / (c.fluid.rho * c.imp.D ** 2); const o = M.npAt(c, N, res.ctx); if (prev != null) maxJump = Math.max(maxJump, Math.abs(Math.log(o.Np / prev))); prev = o.Np; }
  ok(maxJump < 0.12, 'Np continuo en Re = 0,1…10⁶ (salto máx. por paso ' + maxJump.toFixed(3) + ')');
  const lam = M.npAt(c, 1 * c.fluid.mu / (c.fluid.rho * c.imp.D ** 2), res.ctx); near(lam.Np * 1, 43.2 / 1, 1e-9, 'laminar Np = Kp/Re (Kp 43,2, Re = 1)');
  ok(M.npAt(c, 1e4 * c.fluid.mu / (c.fluid.rho * c.imp.D ** 2), res.ctx).regime === 'turb', 'Re = 10⁴ es turbulento');
}

sec('Estados de validez: nunca un número sin aviso');
{
  const a = M.compute(mk(c => { setType(c, 'anchor'); c.baffles.on = false; }));
  ok(a.P.v == null && a.P.st === 'none', 'ancla turbulenta → sin correlación'); ok(!a.mix.valid, 'ancla: sin tiempo de mezcla'); ok(a.motor == null, 'ancla: sin motor');
  const lam = M.compute(mk(c => { setType(c, 'anchor'); c.baffles.on = false; c.fluid.rho = 1261; c.fluid.mu = 1.41; c.imp.rpm = 0.1; }));
  ok(lam.regime === 'lam' && lam.P.v > 0 && lam.P.st === 'oor', 'ancla laminar: Kp con extrapolación → fuera de rango');
  const nb = M.compute(mk(c => { c.baffles.on = false; }));
  ok(nb.Np.st === 'oor' && /cota superior/i.test(nb.Np.notes.join(' ')), 'sin bafles: Np es una cota superior (fuera de rango)'); ok(!nb.mix.valid, 'sin bafles: sin tiempo de mezcla'); ok(nb.alerts.some(x => /vórtice/.test(x.text)), 'sin bafles: alerta de vórtice');
  const nbm = M.compute(mk(c => { c.baffles.on = false; c.imp.NpUnb = 0.9; })); ok(nbm.Np.v < M.compute(M.defaultConfig()).Np.v && nbm.Np.st !== 'ok', 'Np sin bafles cargado por el usuario: interpola (aprox.)');
  const sh = M.compute(mk(c => { c.baffles.len = 1; })); ok(sh.Np.st !== 'ok' && sh.alerts.some(x => /cubren sólo/.test(x.text)), 'bafles acortados: aproximación y aviso');
  const rect = M.compute(mk(c => { c.tank.shape = 'rect'; c.tank.L = 2; c.tank.W = 1.5; })); ok(!rect.mix.valid, 'rectangular: sin tiempo de mezcla'); ok(rect.V === 2 * 1.5 * 2, 'rectangular: volumen');
  const ov = M.compute(mk(c => { c.imp.NpOv = 2; })); near(ov.Np.v, 2, 1e-12, 'Np del fabricante reemplaza'); ok(ov.manual, 'marcado como dato del usuario');
  const out = M.compute(mk(c => { c.imp.D = 1.9; })); ok(out.alerts.some(x => x.sev === 'error' && /pared|bafles/.test(x.text)), 'D grande: choque con pared/bafles');
  const dt = M.compute(mk(c => { c.imp.D = 1.4; c.baffles.on = false; })); ok(dt.alerts.some(x => /D\/T/.test(x.text)), 'D/T fuera de lo habitual');
  const liq = M.compute(mk(c => { c.imp.C = 2.2; })); ok(liq.alerts.some(x => x.sev === 'error' && /fuera del líquido/.test(x.text)), 'impulsor fuera del líquido');
  const col = M.compute(mk(c => { c.imp.nImp = 2; c.imp.spacing = 0.05; })); ok(col.alerts.some(x => x.sev === 'error' && /chocan entre sí/.test(x.text)), 'impulsores que chocan entre sí');
  const bot = M.compute(mk(c => { c.imp.C = 0.05; })); ok(bot.alerts.some(x => x.sev === 'error' && /fondo/.test(x.text)), 'impulsor contra el fondo');
  const visc = M.compute(mk(c => { c.fluid.rho = 1261; c.fluid.mu = 1.41; c.imp.rpm = 20; })); ok(visc.alerts.some(x => /innecesarios/.test(x.text)), 'bafles con fluido muy viscoso: aviso');
  const bad = M.compute(mk(c => { c.imp.D = 0; })); ok(!bad.ok, 'datos inválidos → ok:false, sin excepción');
}

sec('Sólidos (Zwietering), gas (Michel–Miller, Van\'t Riet) y motor');
{
  const c = mk(c => { setType(c, 'rushton'); c.imp.D = 1; c.imp.C = 0.5; c.imp.nb = 6; c.imp.W = 0.2; c.fluid.solids = { on: true, rhoS: 2650, dp: 200, X: 1 }; });
  const r = M.compute(c), nu = 0.001002 / 998.2, S = 4.1;
  const Njs = S * nu ** 0.1 * (200e-6) ** 0.2 * (9.80665 * (2650 - 998.2) / 998.2) ** 0.45 * 1 ** 0.13 / 1 ** 0.85;
  near(r.solids.Njs, Njs, 1e-9, 'N_js de Zwietering, Rushton T/D = 2'); ok(r.solids.st === 'ok', 'Zwietering en rango: ok');
  const pbt = M.compute(mk(c => { c.fluid.solids = { on: true, rhoS: 2650, dp: 200, X: 1 }; })); ok(pbt.solids.st === 'none' && pbt.solids.Njs == null, 'PBT: sin S verificado → sin correlación');
  const pbt2 = M.compute(mk(c => { c.fluid.solids = { on: true, rhoS: 2650, dp: 200, X: 1 }; c.imp.SOv = 6; })); ok(pbt2.solids.Njs > 0, 'PBT con S del usuario → calcula');
  const g = M.compute(mk(c => { setType(c, 'rushton'); c.imp.rpm = 150; c.fluid.gas = { on: true, Qh: 30, coal: true }; })).gas;
  const base = M.compute(mk(c => { setType(c, 'rushton'); c.imp.rpm = 150; })), N = 2.5, D = base.D, Q = 30 / 3600;
  const Pg = Math.min(base.P.v, 0.783 * Math.pow(base.P.v ** 2 * N * D ** 3 / Q ** 0.56, 0.459)); near(g.Pg, Pg, 1e-9, 'Pg de Michel–Miller'); ok(g.Pg <= base.P.v, 'Pg ≤ P₀');
  const area = Math.PI, vs = Q / area, kla = 0.026 * Math.pow(Pg / base.V, 0.4) * Math.pow(vs, 0.5); near(g.kla.v, kla, 1e-9, "kLa de Van't Riet (coalescente)");
  const nc = M.compute(mk(c => { setType(c, 'rushton'); c.imp.rpm = 150; c.fluid.gas = { on: true, Qh: 30, coal: false }; })).gas; near(nc.kla.v, 0.002 * Math.pow(Pg / base.V, 0.7) * Math.pow(vs, 0.2), 1e-9, 'kLa no coalescente');
  const fl = M.compute(mk(c => { setType(c, 'rushton'); c.imp.rpm = 30; c.fluid.gas = { on: true, Qh: 300, coal: true }; })).gas; ok(fl.flooded === true, 'inundación a bajas rpm y mucho gas');
  const pg = M.compute(mk(c => { c.fluid.gas = { on: true, Qh: 30, coal: true }; })); ok(pg.gas.PgSt === 'oor', 'gas con PBT: potencia con gas fuera de rango');
}

sec('Simulación del colorante');
{
  for (const [lbl, f] of [['ejemplo', null], ['rushton', c => setType(c, 'rushton')], ['ancla', c => { setType(c, 'anchor'); c.baffles.on = false; }], ['cónico', c => { c.tank.bottom = 'cone'; c.tank.Ht = 3; }], ['2 impulsores', c => { c.imp.nImp = 2; c.imp.spacing = 0.8; }]]) {
    const cfg = mk(f), res = M.compute(cfg), sim = M.simBuild(cfg, res), { nx, nz, Fx, Fz, mask } = sim, nc = nx + 1;
    let div = 0, leak = 0;
    for (let k = 0; k < nz; k++) for (let i = 0; i < nx; i++) if (mask[i + nx * k]) div = Math.max(div, Math.abs(Fx[i + 1 + nc * k] - Fx[i + nc * k] + Fz[i + nx * (k + 1)] - Fz[i + nx * k]));
    for (let k = 0; k < nz; k++) for (let i = 0; i <= nx; i++) if (!((i > 0 && mask[i - 1 + nx * k]) && (i < nx && mask[i + nx * k]))) leak = Math.max(leak, Math.abs(Fx[i + nc * k]));
    for (let k = 0; k <= nz; k++) for (let i = 0; i < nx; i++) if (!((k > 0 && mask[i + nx * (k - 1)]) && (k < nz && mask[i + nx * k]))) leak = Math.max(leak, Math.abs(Fz[i + nx * k]));
    ok(div < 1e-12, lbl + ': flujo de divergencia nula (' + div.toExponential(1) + ')'); ok(leak === 0, lbl + ': sin flujo a través de paredes');
    const tau = M.simCalibrate(sim, 0.6 * sim.R, 0.8 * res.H, 0.95); ok(tau > 0, lbl + ': calibra el 95 %');
    M.simInject(sim, 0.6 * sim.R, 0.8 * res.H); const m0 = M.simMass(sim); near(m0 / sim.nf, 1, 1e-12, lbl + ': masa inicial = nº de celdas (c̄ = 1)');
    let hPrev = -1, mono = true; for (let s = 0; s < 40; s++) { M.simStep(sim, 100); const h = M.simHomog(sim); if (h < hPrev - 1e-9) mono = false; hPrev = h; }
    near(M.simMass(sim), m0, 1e-12, lbl + ': masa conservada'); ok(mono, lbl + ': homogeneidad no decrece'); let mn = 1e9; for (let n = 0; n < sim.c.length; n++) if (mask[n]) mn = Math.min(mn, sim.c[n]); ok(mn >= -1e-12, lbl + ': concentración no negativa');
  }
  const cfg = M.defaultConfig(), res = M.compute(cfg), sim = M.simBuild(cfg, res), tau95 = M.simCalibrate(sim, 0.6 * sim.R, 1.6, 0.95), k = res.mix.t95 / tau95;
  M.simInject(sim, 0.6 * sim.R, 1.6); let t = 0, found = null; while (sim.steps < 20000 && found == null) { M.simStep(sim, 5); if (M.simHomog(sim) >= 0.95) found = sim.tau * k; }
  near(found, res.mix.t95, 0.02, 'la animación llega al 95 % en el t95 de la correlación');
}

sec('Todas las combinaciones sin errores ni NaN (cálculo + dibujo)');
{
  let n = 0, badc = 0;
  for (const shape of ['cyl', 'rect']) for (const bottom of ['flat', 'tori', 'hemi', 'cone']) for (const t of M.IMP_ORDER) for (const nI of [1, 3]) for (const baf of [true, false]) {
    if (shape === 'rect' && bottom !== 'flat') continue;
    const cfg = mk(c => { c.tank.shape = shape; c.tank.bottom = bottom; c.tank.Ht = 2.8; c.tank.L = 2.4; c.tank.W = 1.6; c.baffles.on = baf; setType(c, t); c.imp.nImp = nI; c.imp.spacing = 0.7; });
    cfg.fluid.solids = { on: n % 2 === 0, rhoS: 2650, dp: 200, X: 3 }; cfg.fluid.gas = { on: n % 3 === 0, Qh: 20, coal: n % 2 === 0 };
    let r; try { r = M.compute(cfg); const L = M.Draw.side(cfg, r, { flow: true, phase: 1 }), T = M.Draw.top(cfg, r, {});
      const txt = L.below + L.fixedAbove + L.impHtml + L.flowHtml + L.dims + T.static + T.dims + M.Draw.impTopSVG(cfg, r, T, 1, false) + M.summaryText(cfg, r) + JSON.stringify(r.alerts);
      if (/NaN|undefined|Infinity/.test(txt)) { badc++; console.log('  NaN en', shape, bottom, t, nI, baf); }
      const vals = [r.Re.v, r.P.v, r.Q.v, r.mix.t95, r.motor && r.motor.Pm].filter(v => v != null); if (vals.some(v => !isFinite(v))) { badc++; console.log('  no finito en', shape, bottom, t, nI, baf); }
    } catch (e) { badc++; console.log('  excepción', shape, bottom, t, nI, baf, e.message); }
    n++;
  }
  ok(badc === 0, n + ' combinaciones sin errores (problemas: ' + badc + ')');
  const f = M.fnum; ok(f(2, 3) === '2,00' && f(0.67, 3) === '0,670' && f(577.6557, 4) === '577,7' && f(6.7e5, 3) === '6,70·10⁵' && f(1234567, 4) === '1,235·10⁶', 'formato numérico en español');
}

sec('Búsqueda del mejor agitador');
{
  const c = M.defaultConfig(), r = M.compute(c), o = M.optimize(c, { basis: 't95', target: r.mix.t95 });
  ok(o.rows.length > 50 && o.rows.length + o.skipped.noData + o.skipped.clash === o.total, 'a igual t95: cuenta todas las combinaciones (' + o.rows.length + '/' + o.total + ')');
  ok(o.rows.every(x => Math.abs(x.t95 / r.mix.t95 - 1) < 1e-6), 'a igual t95: todas llegan al objetivo');
  const best = o.rows.filter(x => x.st !== 'oor').sort((a, b) => a.P - b.P)[0]; ok(best && best.DT > 0.49 && best.P < r.P.v, 'la de menor potencia usa el diámetro mayor');
  const again = M.compute(Object.assign({}, c, { imp: best.imp })); near(again.P.v, best.P, 1e-9, 'aplicar una fila reproduce su potencia');
  const p = M.optimize(c, { basis: 'power', target: r.P.v }); ok(p.rows.length > 0 && p.rows.every(x => Math.abs(x.P / r.P.v - 1) < 1e-6), 'a igual potencia');
  const n = M.optimize(c, { basis: 'rpm', target: 90 }); ok(n.rows.length > 0 && n.rows.every(x => x.rpm === 90), 'a iguales rpm');
  const v = mk(c => { c.fluid.rho = 1261; c.fluid.mu = 1.41; c.baffles.on = false; });
  ok(M.optimize(v, { basis: 't95', target: 60 }).rows.length === 0, 'viscoso: sin t95, no inventa un ranking');
  const vr = M.optimize(v, { basis: 'rpm', target: 1 }); ok(vr.rows.some(x => x.type === 'anchor') && vr.rows.every(x => x.t95 == null), 'viscoso a iguales rpm: incluye ancla, sin t95');
  ok(M.optimize(c, { basis: 't95', target: NaN }).rows.length === 0, 'sin objetivo: tabla vacía');
  ok(JSON.stringify(c) === JSON.stringify(M.defaultConfig()), 'la búsqueda no modifica la configuración');
}

sec('Corregir todo');
{
  const base = M.autoFix(M.defaultConfig());
  ok(base.changes.length === 0, 'el ejemplo no tiene nada que corregir');
  const rc = mk(c => { c.tank.shape = 'rect'; c.tank.L = 3; c.tank.W = 2; c.tank.H = 1.5; c.imp.type = 'rushton'; Object.assign(c.imp, M.impDefaults('rushton', 0.8, 2.76, 1.5), { D: 0.8, nb: 4 }); });
  const antes = JSON.stringify(rc), r0 = M.compute(rc), fx = M.autoFix(rc), r1 = M.compute(fx.cfg);
  ok(r0.Np.st === 'oor' && !r0.mix.valid, 'tanque rectangular: parte fuera de rango');
  ok(fx.cfg.tank.shape === 'cyl' && Math.abs(r1.V / r0.V - 1) < 0.005, 'pasa a cilíndrico con el mismo volumen');
  ok(r1.Np.st !== 'oor' && r1.mix.valid && r1.mix.st !== 'oor' && fx.pending.length === 0, 'después: nada fuera de rango ni pendiente');
  ok(fx.cfg.imp.nb === 4 && fx.after.motor <= fx.before.motor, 'no toca las palas si no hace falta');
  ok(fx.changes.some(t => /cilíndrico/.test(t)) && fx.changes.some(t => /Bafles/.test(t)), 'lista lo que cambia');
  ok(JSON.stringify(rc) === antes, 'no modifica la configuración recibida');
  ok(M.autoFix(fx.cfg).changes.length === 0, 'aplicarlo dos veces no cambia nada más');
  const big = M.autoFix(mk(c => { c.imp.D = 1.9; c.imp.C = 2.4; }));
  ok(!M.compute(big.cfg).alerts.some(a => a.sev === 'error'), 'resuelve choques e impulsor fuera del líquido');
  const flat = M.autoFix(mk(c => { c.tank.T = 6; c.tank.H = 1.5; c.imp.D = 2; })), rf = M.compute(flat.cfg);
  ok(rf.H / rf.T > 0.99 && rf.H / rf.T < 1.01 && rf.mix.st !== 'oor', 'tanque muy chato: mismo volumen con H = T');
  const visc = mk(c => { c.fluid.rho = 1261; c.fluid.mu = 1.41; }), fv = M.autoFix(visc);
  ok(fv.cfg.fluid.mu === 1.41 && fv.pending.length > 0, 'no cambia el fluido y avisa lo que queda');
  const sol = M.autoFix(mk(c => { c.fluid.solids.on = true; c.imp.rpm = 20; c.imp.type = 'rushton'; Object.assign(c.imp, M.impDefaults('rushton', 0.67, 2, 2)); }));
  ok(M.compute(sol.cfg).solids.suspended, 'sube las rpm hasta suspender los sólidos');
  const sr = M.autoFix(mk(c => { c.tank.shape = 'rect'; c.fluid.solids.on = true; })), rs = M.compute(sr.cfg);
  ok(rs.solids.st !== 'oor' && rs.solids.suspended, 'sólidos en tanque rectangular: T/D queda dentro de la tabla');
  const again = M.IMP_ORDER.filter(type => {
    const c = mk(c => { c.tank.shape = 'rect'; c.fluid.solids.on = true; const D = M.r3(M.DT_DEFAULT[type] * 2); Object.assign(c.imp, M.impDefaults(type, D, 2, 2), { type, D, spacing: D }); });
    return M.autoFix(M.autoFix(c).cfg).changes.length;
  });
  ok(!again.length, 'con sólidos alcanza con apretar una vez ' + again.join(', '));
}

{
  const stuck = [];
  for (const type of M.IMP_ORDER) for (const shape of ['cyl', 'rect']) {
    const c = mk(c => {
      c.tank.shape = shape; const D = M.r3(M.DT_DEFAULT[type] * 2);
      Object.assign(c.imp, M.impDefaults(type, D, 2, 2), { type, D, spacing: D });
      if (type === 'anchor' || type === 'ribbon') { c.baffles.on = false; c.imp.h = 1.4; c.imp.C = 0.75; }
    });
    const f = M.autoFix(c);
    if (f.pending.length || M.autoFix(f.cfg).changes.length) stuck.push(type + ' ' + shape);
  }
  ok(!stuck.length, 'con agua, cualquier agitador queda dentro de rango de una sola vez ' + stuck.join(', '));
  const mar = M.autoFix(mk(c => { c.imp.type = 'marine'; Object.assign(c.imp, M.impDefaults('marine', 0.5, 2, 2), { D: 0.5 }); }));
  ok(mar.cfg.imp.type === 'hydro' && mar.changes.some(t => /^Agitador: Hélice marina → Hidrofoil/.test(t)), 'hélice marina: propone hidrofoil y lo anuncia');
}

sec('Adaptar agitador y bafles al cambiar el tanque');
{
  const big = mk(c => { c.tank.T = 37; c.tank.Ht = 10; c.tank.H = 9; c.imp.D = 12.4; c.imp.W = 2.48; c.imp.dh = 1.86; c.imp.C = 3; c.baffles.w = 3.7; c.baffles.len = 9; });
  const c = JSON.parse(JSON.stringify(big)), prev = Object.assign({}, c.tank); c.tank.shape = 'rect';
  ok(!M.fitsTank(c) && M.fitToTank(c, prev, true) && M.fitsTank(c), 'cilindro grande → rectangular chico: queda adentro');
  ok(!M.compute(c).alerts.some(a => /choca con la pared|choca con los bafles/.test(a.text)), 'sin choques después de adaptar');
  const rect = Object.assign({}, c.tank); c.tank.shape = 'cyl'; M.fitToTank(c, rect, true);
  near(c.imp.D, 12.4, 1e-2, 'ida y vuelta recupera D'); near(c.baffles.w, 3.7, 1e-2, 'ida y vuelta recupera el ancho de bafle');
  const thin = mk(); thin.tank.shape = 'rect'; thin.tank.L = 10; thin.tank.W = 0.5; M.fitToTank(thin, M.defaultConfig().tank, true); ok(M.fitsTank(thin), 'rectángulo alargado: entra por el lado corto');
  const same = mk(), cyl = Object.assign({}, same.tank); same.tank.shape = 'rect'; ok(!M.fitToTank(same, cyl, true) && same.imp.D === 0.67, 'tamaños parecidos: no toca el agitador');
  const broken = mk(c => { c.tank.shape = 'rect'; c.imp.D = 12.4; }), was = Object.assign({}, broken.tank); broken.tank.shape = 'cyl'; broken.tank.T = 37;
  M.fitToTank(broken, was, true); ok(broken.imp.D === 12.4, 'diseño ya roto: al volver al cilindro no se agranda');
}

sec('Informe en PDF');
{
  const pdf = M.pdfBuild([{ titulo: 'Simulación (prueba) \\ μ ρ 10⁵ m³ —' }, { tabla: Array.from({ length: 90 }, (x, i) => ['fila ' + i, 'un texto largo '.repeat(8)]), anchos: [0.3, 0.7] },
    { imagen: { datos: '\xff\xd8\xff\xd9', w: 800, h: 600 }, leyenda: 'Figura' }], 'pie');
  ok(pdf.startsWith('%PDF-1.4') && pdf.trimEnd().endsWith('%%EOF'), 'cabecera y final de PDF');
  ok(/\/Count [2-9]/.test(pdf), 'una tabla larga pasa a más de una hoja');
  ok(Array.from(pdf).every(c => c.charCodeAt(0) < 256), 'sólo bytes');
  ok(pdf.includes('(Simulación \\(prueba\\) \\\\ µ rho 10^5 m³ \x97)'), 'acentos, símbolos y paréntesis escritos bien');
  const xref = +pdf.match(/startxref\n(\d+)/)[1], filas = pdf.slice(xref).split('\n').slice(3).filter(l => / 00000 n /.test(l));
  ok(pdf.slice(xref, xref + 4) === 'xref' && filas.every((l, i) => pdf.startsWith((i + 1) + ' 0 obj', +l.slice(0, 10))), 'la tabla de referencias apunta a cada objeto');
}

sec('Simulación en el navegador: agitadores de pared y malla');
{
  const vm = require('vm'), ctx = { console }; ctx.globalThis = ctx; ctx.window = ctx; vm.createContext(ctx);
  for (const id of ['core', 'lbm']) vm.runInContext(html.match(new RegExp('<script id="' + id + '">([\\s\\S]*?)</script>'))[1], ctx, { filename: id });
  const L = ctx.MixLbm, C = ctx.MixCore, dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2];
  for (const az of [0, 90, 180, 251]) {
    const e = L.unitAxes(az), cr = [e.x[1] * e.y[2] - e.x[2] * e.y[1], e.x[2] * e.y[0] - e.x[0] * e.y[2], e.x[0] * e.y[1] - e.x[1] * e.y[0]];
    ok(Math.abs(dot(e.x, e.y)) < 1e-12 && Math.abs(dot(cr, e.z) - 1) < 1e-12, 'ejes propios x, y, z a ' + az + '°: ortogonales y a derechas');
  }
  const cfg = C.defaultConfig(); Object.assign(cfg.tank, { T: 20, H: 6, Ht: 7 }); const geom = C.tankGeom(cfg.tank);
  const side = { n: 2, props: 2, D: 2.5, nb: 2, rpm: 25, z: 4.5, wallDist: 1.5, gap: 3, W: 0.3, theta: 25, azimut: 180, ah: 0, av: 0, same: true };
  const jet = r => r.axis.map(v => -v), inward = r => { const h = Math.hypot(r.pos[0], r.pos[1]); return [-r.pos[0] / h, -r.pos[1] / h, 0]; };
  const d = L.describe(cfg, geom, side);
  ok(d.rotors.length === 4 && L.check(cfg, geom, side).length === 0, 'dos agitadores de dos hélices: cuatro rotores, sin objeciones');
  near(dot(jet(d.rotors[0]), inward(d.rotors[0])), 1, 1e-9, 'por defecto empuja perpendicular a la pared, hacia adentro');
  near(Math.hypot(d.rotors[0].pos[0], d.rotors[0].pos[1]), 8.5, 1e-9, 'primera hélice a la distancia pedida de la pared');
  near(Math.hypot(...d.rotors[1].pos.map((v, i) => v - d.rotors[0].pos[i])), 3, 1e-9, 'segunda hélice a la separación pedida');
  const down = L.describe(cfg, geom, Object.assign({}, side, { av: -45 }));
  near(jet(down.rotors[0])[2], -Math.SQRT1_2, 1e-9, 'ángulo vertical negativo: empuja hacia abajo');
  ok(down.rotors[1].pos[2] < down.rotors[0].pos[2] && Math.hypot(down.rotors[1].pos[0], down.rotors[1].pos[1]) < Math.hypot(down.rotors[0].pos[0], down.rotors[0].pos[1]), 'con el eje inclinado, la segunda hélice queda más adentro y más abajo');
  const turned = L.describe(cfg, geom, Object.assign({}, side, { ah: 30 }));
  for (const i of [0, 2]) near(dot(jet(turned.rotors[i]), L.unitAxes(i ? 360 : 180).x), 0.5, 1e-9, 'ángulo horizontal positivo gira hacia el x propio del agitador ' + (i / 2 + 1));
  const own = Object.assign({}, side, { same: false, units: [{ azimut: 180, ah: 0, av: 0 }, { azimut: 90, ah: -20, av: 10 }] });
  const o = L.describe(cfg, geom, own);
  near(jet(o.rotors[2])[2], Math.sin(10 * Math.PI / 180), 1e-9, 'cada agitador con sus propios ángulos');
  near(o.rotors[2].pos[1], 8.5, 1e-9, 'cada agitador en su posición en la pared');
  near(dot(jet(o.rotors[0]), inward(o.rotors[0])), 1, 1e-9, 'el otro agitador no cambia');
  for (const s of [side, null]) {
    const dd = L.describe(cfg, geom, s);
    for (const budget of [180, 1200]) {
      const pl = L.plan(dd, 3e8, budget, 9e6, false), cells = N => dd.D / (dd.T / N);
      ok(cells(pl.N) >= L.MIN_D && (!pl.coarse || cells(pl.coarse) >= L.MIN_D), (s ? 'pared' : 'central') + ', ' + budget + ' s: el agitador nunca mide menos de ' + L.MIN_D + ' celdas');
    }
  }
  ok(L.check(cfg, geom, Object.assign({}, side, { D: 0.3 })).length > 0, 'hélice demasiado chica: no se simula');
  ok(L.check(cfg, geom, Object.assign({}, side, { z: 6.5 })).length > 0, 'hélice fuera del líquido: no se simula');
  const low = L.check(cfg, geom, Object.assign({}, side, { z: 0.8, av: -20 }));
  ok(low.some(t => /hélice 1 toca el fondo/.test(t)) && low.some(t => /hélice 2 toca el fondo/.test(t)) && low.length === 2, 'el aviso dice qué hélice toca el fondo, una sola vez cada una');
  ok(L.check(cfg, geom, Object.assign({}, side, { z: 5.5 })).every(t => /sale del líquido/.test(t)), 'el aviso dice que la hélice sale del líquido');
  ok(L.check(cfg, geom, Object.assign({}, side, { wallDist: 0 })).some(t => /contra la pared/.test(t)), 'el aviso dice que la hélice da contra la pared');
  {
    const big = C.defaultConfig(); Object.assign(big.tank, { T: 30, H: 8, Ht: 9 });
    const bd = L.describe(big, C.tankGeom(big.tank), Object.assign({}, side, { D: 2.9, z: 6 }));
    const fina = L.plan(bd, 5e8, 1200, 9e6, false), extra = L.plan(bd, 5e8, 3600, 16e6, false);
    ok(extra.N > fina.N && extra.seconds > fina.seconds && L.cellsFor(bd, extra.N) <= 16e6, 'extrafina: malla más fina que «muy fina», sin pasar la memoria prevista');
  }
  {
    const n = 40, data = new Uint8Array(n * n * n);                      // velocidad que decrece desde el centro: la superficie es una esfera
    for (let k = 0; k < n; k++) for (let j = 0; j < n; j++) for (let i = 0; i < n; i++) data[i + n * (j + n * k)] = Math.max(0, Math.round(255 - 12 * Math.hypot(i - 20, j - 20, k - 20)));
    const m = L.isoMesh({ nx: n, ny: n, nz: n, data, max: 1, d: 0.5, x0: -10, y0: -10, z0: -10 }, 135 / 255);
    let off = 0, inward = 0;
    for (let i = 0; i < m.pos.length; i += 3) {
      const r = Math.hypot(m.pos[i], m.pos[i + 1], m.pos[i + 2]);
      off = Math.max(off, Math.abs(r - 5)); if ((m.pos[i] * m.nor[i] + m.pos[i + 1] * m.nor[i + 1] + m.pos[i + 2] * m.nor[i + 2]) / r < 0.9) inward++;
    }
    ok(m.pos.length > 9000 && off < 0.3 && inward === 0, 'vista 3D: la superficie de una esfera sale con su radio y sus normales (desvío ' + off.toFixed(2) + ')');
  }
  {
    const s = { nx: 20, ny: 20, nz: 20, dx: 0.5, x0: -5, y0: -5, z0: 0, flags: new Uint32Array(8000) }, U = new Float32Array(32000);
    for (let i = 0; i < 8000; i++) { U[4 * i] = 0.3; U[4 * i + 1] = 0.4; }          // todo el líquido va a (0,3; 0,4; 0)
    const paso = axis => L.through(s, U, { pos: [0, 0, 5], axis, D: 3 });
    ok(Math.abs(paso([-0.6, -0.8, 0]) - 0.5) < 1e-6 && Math.abs(paso([0.6, 0.8, 0]) + 0.5) < 1e-6 && Math.abs(paso([0, 0, -1])) < 1e-6,
      'velocidad a través de una hélice: a favor, al revés y de costado');
  }
  const st = L.setup({ tank: { Lx: d.Lx, Ly: d.Ly, H: d.H, solid: d.solid }, dx: d.T / 80, rotors: d.rotors, rho: d.rho, mu: d.mu, probes: d.probes });
  near(st.fluid * st.dx ** 3, Math.PI / 4 * 400 * 6, 0.03, 'volumen de la malla');
  ok(st.stepsPerRev > 100 && st.tau0 > 0.5, 'paso de tiempo razonable');
}

sec('Textos obligatorios en la interfaz');
for (const s of ['Inyectar colorante', 'Mezclado completo (99,9 %)', 'Visualización aproximada, no es CFD', 'Esquemático, no es CFD', 'no reemplazan la verificación del fabricante', 'Medidas estándar', 'Estimación fuera de rango', 'Sin correlación disponible', 'x20', 'Copiar resumen', 'Corregir todo', 'Deshacer', 'Restablecer ejemplo', 'Guardar la actual'])
  ok(html.includes(s), 'index.html contiene «' + s + '»');
ok(!/<script[^>]+src=/.test(html) && !/<link[^>]+href=["']https?:/.test(html) && !/@import/.test(html), 'archivo autocontenido: sin scripts ni estilos externos');

console.log('\n' + (fail ? '✖ ' + fail + ' fallas, ' : '✔ ') + pass + ' comprobaciones correctas');
process.exit(fail ? 1 : 0);
