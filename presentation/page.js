/* Graphiques et réglages de la page. Toutes les valeurs viennent de donnees.js, écrit par le moteur. */
{
const D = window.DONNEES;
const $ = id => document.getElementById(id);
const nb = (x, n = 0) => { const [e, d] = Math.abs(x).toFixed(n).split('.'); return (x < 0 ? '−' : '') + e.replace(/\B(?=(\d{3})+$)/g, '\u202f') + (d ? ',' + d : ''); };
const environ = x => { const p = 10 ** (Math.floor(Math.log10(Math.abs(x))) - 2); return nb(Math.round(x / p) * p); };
const COULEURS = { S1: 'var(--s1)', S2: 'var(--s2)', S3: 'var(--s3)' };

/* Petit assistant SVG : redessine à la largeur réelle, donc sans texte étiré. */
const el = (nom, a, texte) => `<${nom} ${Object.entries(a).map(([k, v]) => `${k}="${v}"`).join(' ')}>${texte ?? ''}</${nom}>`;
const texte = (x, y, t, a = {}) => el('text', { x, y, 'font-size': 15, ...a }, t);
const ligne = (d, a = {}) => el('path', { d, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, ...a });
const dessins = new Map();
const taille = new ResizeObserver(es => es.forEach(e => dessins.get(e.target)()));
function dessiner(svg, hauteur, trace) {
  let avant = 0;
  dessins.set(svg, () => {
    const l = svg.clientWidth;
    if (!l || l === avant) return;
    avant = l;
    const h = hauteur(l);
    svg.setAttribute('viewBox', `0 0 ${l} ${h}`);
    svg.style.height = h + 'px';
    svg.innerHTML = trace(l, h);
  });
  taille.observe(svg);
}

/* 1. Ouverture : rejets à gauche, besoins à droite, sur une échelle de température commune. */
function strates(l, h) {
  const { froid, air, fumees } = D.rejets, petit = l < 700;
  const marge = Math.max(l * .04, 18), int = Math.min(l, 1240) - 2 * marge, x0 = (l - Math.min(l, 1240)) / 2 + marge;
  const coupe = petit ? 96 : 104;                                   // au-dessus : fumées, échelle resserrée
  const y = T => T > 70 ? 20 + (230 - T) / 110 * (coupe - 34) : coupe + (70 - T) / 64 * (h - coupe);
  const k = int * (petit ? .60 : .55) / froid.energie, xs = x0 + (petit ? 44 : 62);
  const bandes = [['--t220', 0, coupe], ['--t70', coupe, y(60)], ['--t60', y(60), y(45)], ['--t45', y(45), y(30)], ['--t30', y(30), y(13)], ['--t13', y(13), h + 1]];
  let s = bandes.map(([c, a, b]) => el('rect', { x: 0, y: a, width: l, height: b - a + .5, fill: `var(${c})` })).join('');
  s += [13, 30, 45, 60].map(T => texte(x0, y(T) - 6, `${T} °C`, { 'font-size': 14, opacity: .85 })).join('');
  s += ligne(`M0 ${coupe}H${l}`, { 'stroke-width': 1, 'stroke-dasharray': '2 5', opacity: .7 });
  s += texte(l - x0, coupe - 8, petit ? 'échelle coupée' : 'échelle coupée entre 70 et 120 °C', { 'font-size': 13, 'text-anchor': 'end', opacity: .85 });
  // fumées
  s += ligne(`M${xs} ${y(fumees.T)}L${xs + D.solutions.S3.gaz * k} ${y(fumees.sortie)}`, { 'stroke-width': 6 });
  const xf = xs + D.solutions.S3.gaz * k + 14;
  s += texte(xf, y(200), 'Fumées de la chaudière', { 'font-weight': 600 }) + texte(xf, y(200) + 19, `${fumees.T} → ${fumees.sortie} °C, ${nb(D.solutions.S3.gaz)} MWh de gaz évité`, { 'font-size': 14 });
  // compresseur
  const ya = y(air.T);
  s += el('rect', { x: xs, y: ya - 7, width: air.energie * k, height: 14, fill: 'none', stroke: '#fff', 'stroke-width': 1.5 }) + el('rect', { x: xs + (air.energie - air.repris) * k, y: ya - 7, width: air.repris * k, height: 14, fill: '#fff' });
  s += texte(xs + air.energie * k + 12, ya + 5, petit ? `Compresseur, ${air.T} °C` : `Compresseur d’air, ${air.T} °C : ${nb(air.energie)} MWh, dont ${nb(air.repris)} repris`, { 'font-weight': 600 });
  // groupe froid
  const yf = y(froid.T), ep = petit ? 22 : 30, xr = xs + (froid.energie - froid.repris) * k, xe = xs + froid.energie * k;
  s += `<defs><pattern id="hach" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><path d="M0 0V7" stroke="#fff" stroke-width="1.6" opacity=".75"/></pattern></defs>`;
  s += el('rect', { x: xs, y: yf - ep / 2, width: xr - xs, height: ep, fill: 'url(#hach)', stroke: '#fff', 'stroke-width': 1.5 }) + el('rect', { x: xr, y: yf - ep / 2, width: xe - xr, height: ep, fill: '#fff' });
  s += texte(xs, yf - ep / 2 - 10, `Groupe froid, ${froid.T} °C`, { 'font-weight': 600, 'font-size': petit ? 15 : 18 });
  s += texte(xs, y(30) + 21, `${nb(froid.energie)} MWh rejetés`) + texte(xe, y(30) + 21, `${nb(froid.repris)} repris`, { 'text-anchor': 'end', 'font-weight': 600 });
  // eau chaude
  const et = D.etages, total = et.reduce((a, e) => a + e.energie, 0), xb = petit ? l - x0 - total * k - 6 : x0 + int * .74;
  let x = xb;
  et.forEach((e, i) => { const x2 = x + e.energie * k; s += ligne(`M${x} ${y(e.de)}L${x2} ${y(e.a)}`, { 'stroke-width': 7, ...(i === 2 ? { 'stroke-dasharray': '3 4' } : {}) }); x = x2; });
  const xm = xb + (et[0].energie + et[1].energie) * k;
  s += ligne(`M${xe + 6} ${yf}H${xb + et[0].energie * k * 1.25 - 10}`, { 'stroke-width': 2 }) + ligne(`M${xb + et[0].energie * k * 1.25 - 18} ${yf - 6}l8 6l-8 6`);
  if (petit) s += texte(l - x0, y(60) - 9, 'Eau chaude', { 'text-anchor': 'end', 'font-weight': 600 }) + texte(l - x0, y(13) + 20, 'eau de réseau', { 'text-anchor': 'end', 'font-size': 14 });
  else {
    s += texte(xb - 14, y(52) + 5, 'Eau chaude du site', { 'text-anchor': 'end', 'font-weight': 600, 'font-size': 18 });
    s += texte(x + 12, y(52) + 5, 'vapeur', { 'font-size': 14 }) + texte(xm + 12, y(38) + 5, 'PAC', { 'font-size': 14 }) + texte(xb + et[0].energie * k + 14, y(21) + 5, 'échangeur', { 'font-size': 14 });
    const xa = x0 + int - 26, a = D.appoint;
    s += ligne(`M${xa} ${y(a.entree)}L${xa + a.energie * k} ${y(a.cible)}`, { 'stroke-width': 7 });
    s += ligne(`M${xs + air.energie * k + 420} ${ya}H${xa + a.energie * k / 2}V${y(a.cible) - 12}`) + ligne(`M${xa + a.energie * k / 2 - 6} ${y(a.cible) - 19}l6 8l6 -8`);
    s += texte(l - x0, y(13) + 20, 'Appoint de chaudière', { 'text-anchor': 'end', 'font-size': 14 });
  }
  return s;
}

/* 2. Rampe : l'écart avec la source dit quand la chaleur passe seule et quand il faut une PAC. */
function rampe(l, h) {
  const g = 44, bas = 34, total = D.etages.reduce((a, e) => a + e.energie, 0), TS = D.rejets.froid.T, petit = l < 640;
  const X = q => g + q / total * (l - g), Y = T => 14 + (64 - T) / 58 * (h - bas - 14);
  const teintes = ['var(--froid)', 'var(--s1)', 'var(--reste)'], [a, b, c] = D.etages, q1 = a.energie, q2 = q1 + b.energie;
  let s = [10, 20, 30, 40, 50, 60].map(T => ligne(`M${g} ${Y(T)}H${l}`, { 'stroke-width': 1, stroke: 'var(--rule)' }) + texte(g - 10, Y(T) + 5, T, { 'text-anchor': 'end', 'font-size': 14, style: 'fill:var(--mute)' })).join('');
  s += texte(0, Y(64) + 2, '°C', { 'font-size': 14, style: 'fill:var(--mute)' });
  const qs = q1 + (TS - b.de) / (b.a - b.de) * b.energie;
  s += el('path', { d: `M${X(0)} ${Y(TS)}L${X(0)} ${Y(a.de)}L${X(q1)} ${Y(a.a)}V${Y(TS)}Z`, fill: teintes[0] });
  s += el('path', { d: `M${X(q1)} ${Y(TS)}V${Y(b.de)}L${X(qs)} ${Y(TS)}L${X(q2)} ${Y(b.a)}V${Y(TS)}Z`, fill: teintes[1] });
  s += el('path', { d: `M${X(q2)} ${Y(TS)}V${Y(c.de)}L${X(total)} ${Y(c.a)}V${Y(TS)}Z`, fill: teintes[2] });
  s += ligne(`M${X(0)} ${Y(a.de)}L${X(total)} ${Y(c.a)}`, { 'stroke-width': 4 }) + ligne(`M${g} ${Y(TS)}H${l}`, { 'stroke-width': 2, 'stroke-dasharray': '8 5' });
  [[0, a.de], [q1, a.a], [q2, b.a], [total, c.a]].forEach(([q, T], i) => {
    const fin = i === 3;
    s += el('circle', { cx: X(q) - (fin ? 6 : 0) + (i ? 0 : 6), cy: Y(T) + (fin ? 1.6 : 0), r: 6, fill: 'var(--bg)', stroke: 'currentColor', 'stroke-width': 3 });
    s += texte(X(q) + [8, 0, -8, -20][i], Y(T) + [30, 32, -16, -8][i], `${T} °C`, { 'font-size': petit ? 17 : 24, 'font-weight': 600, stroke: 'var(--bg)', 'stroke-width': 6, 'paint-order': 'stroke', 'text-anchor': ['start', 'middle', 'end', 'end'][i] });
  });
  s += texte(X(0) + 4, Y(TS) - 11, petit ? `Rejet : ${TS} °C` : `Rejet du groupe froid : ${TS} °C, toute l’année`, { 'font-weight': 600 });
  if (!petit) {
    s += texte(X(0) + 14, Y(28.2), 'La chaleur passe seule', { style: 'fill:var(--bg)', 'font-weight': 600, 'font-size': 16 });
    s += texte(X(q2) - 14, Y(TS) + 24, 'Il faut la remonter', { 'text-anchor': 'end' });
    s += ligne(`M${X(q1) - 10} ${Y(TS) + 3}V${Y(a.a) - 4}`, { stroke: 'var(--bg)' }) + texte(X(q1) - 18, Y(32.5) + 5, 'écart de 5 °C', { 'text-anchor': 'end', style: 'fill:var(--bg)', 'font-size': 14 });
  }
  let q = 0;
  D.etages.forEach(e => { s += ligne(`M${X(q)} ${h - bas}V${h}`, { 'stroke-width': 1, stroke: 'var(--mute)' }) + texte(X(q) + (petit ? 5 : 12), h - 8, `${nb(e.energie)} MWh${petit ? '' : ' par an'}`, { 'font-weight': 600 }); q += e.energie; });
  return s + ligne(`M${g} ${h - bas}H${l}`, { 'stroke-width': 2 });
}

/* 3. Règle des résultats possibles. */
const REGLE = 80000;
function regle(l, h) {
  const X = v => v / REGLE * l, y = 74, [bas, haut] = D.fourchette, petit = l < 620;
  let s = Array.from({ length: 81 }, (_, i) => ligne(`M${Math.min(X(i * 1000), l - .5)} ${y + 30}v${i % 10 ? 7 : 16}`, { 'stroke-width': 1, stroke: 'var(--mute)' })).join('');
  s += Array.from({ length: petit ? 5 : 9 }, (_, i) => i * (petit ? 20 : 10)).map((v, i, t) => texte(X(v * 1000), y + 64, i ? nb(v * 1000) : '0', { 'font-size': 14, 'text-anchor': i ? (i === t.length - 1 ? 'end' : 'middle') : 'start', style: 'fill:var(--mute)' })).join('');
  s += el('rect', { x: X(bas), y: y - 22, width: X(haut - bas), height: 44, fill: 'var(--froid)' });
  s += ligne(`M${X(D.pire)} ${y - 22}V${y + 22}`, { 'stroke-width': 4, stroke: 'var(--s2)' }) + ligne(`M${X(D.total.economie)} ${y - 36}V${y + 30}`, { 'stroke-width': 4 });
  s += texte(X(D.total.economie) + 10, y - 30, petit ? 'cas de base' : `cas de base : ${environ(D.total.economie)} €`, { 'font-weight': 600 });
  s += petit ? texte(X(D.pire), y - 32, 'tout contre', { 'text-anchor': 'middle', 'font-size': 14 }) : texte(X(D.pire) - 10, y - 2, 'toutes les erreurs', { 'text-anchor': 'end' }) + texte(X(D.pire) - 10, y + 16, 'contre le projet', { 'text-anchor': 'end' });
  if (!petit) {
    s += texte(X(D.total.economie) - 10, y - 30, 'erreurs en partie compensées', { 'text-anchor': 'end' });
    s += texte(X(bas) + 10, y + 5, `${environ(Math.round(bas / 1000) * 1000)} €`, { style: 'fill:var(--bg)', 'font-weight': 600 }) + texte(X(haut) - 10, y + 5, `${environ(Math.round(haut / 1000) * 1000)} €`, { 'text-anchor': 'end', style: 'fill:var(--bg)', 'font-weight': 600 });
  }
  return s;
}

/* 4. Barres simples, en HTML. */
$('g-jauges').innerHTML = D.controles.map(c => {
  const p = c.valeur / c.limite * 100, n = c.u === 'kW' && c.limite < 100 ? 1 : 0, juste = p >= 100;
  return `<div class="jauge${juste ? ' juste' : ''}"><span>${c.nom}</span><b>${nb(c.valeur, n)} pour ${nb(c.limite, n)} ${c.u} au plus${juste ? ', marge nulle' : ''}</b><i style="--p:${p}%"></i></div>`;
}).join('');
{
  const [avant, s1, s2] = D.charge, pc = x => x / avant * 100;
  $('g-reste').innerHTML = [['Chaleur à fournir aujourd’hui', avant, 0], ['Après l’eau chaude', s1, avant - s1, 'S1'], ['Après le compresseur : base de calcul de l’économiseur', s2, s1 - s2, 'S2']]
    .map(([t, v, moins, c]) => `<div><span>${t}</span><b>${nb(v)} MWh</b><i style="--p:${pc(v)}%">${moins ? `<span style="--q:${pc(moins)}%;--c:${COULEURS[c]}"></span>` : ''}</i></div>`).join('');
}
{
  const gz = D.solutions, p = x => x / D.gaz_total * 100;
  $('g-gaz').innerHTML = `<div class="barre">${Object.entries(gz).map(([i, s]) => `<i style="--p:${p(s.gaz)}%;--c:${COULEURS[i]}"></i>`).join('')}<i style="--p:${100 - p(D.total.gaz)}%;--c:var(--reste)"></i></div>
<div class="txt"><span><b>${nb(D.total.gaz)} MWh évités</b>, soit ${nb(p(D.total.gaz), 1)} % du gaz de la chaufferie</span><span>${nb(D.gaz_total)} MWh PCI de gaz brûlés par an aujourd’hui</span></div>`;
  const max = Math.max(...Object.values(gz).map(s => s.economie));
  document.querySelectorAll('#t-solutions tr[data-s]').forEach(tr => tr.cells[1].insertAdjacentHTML('beforeend', `<i class="part" style="--p:${gz[tr.dataset.s].economie / max * 100}%;--c:${COULEURS[tr.dataset.s]}"></i>`));
  const titres = ['', 'Économie, €/an', 'Gaz évité, MWh PCI/an', 'CO₂ évité, t/an', 'Prime, €, une fois', 'Fiche CEE'];
  document.querySelectorAll('.solutions tr[data-s],.solutions tfoot tr').forEach(tr => [...tr.cells].forEach((c, i) => { if (i) c.dataset.l = titres[i]; }));
}
{
  const debut = 2025, fin = 2031.6, x = a => (a - debut) / (fin - debut) * 100;
  const fiches = [['IND-UT-137', 2026.394, 2031, 'valable', ''], ['IND-UT-103', debut, fin, 'en vigueur, début non daté dans le texte', ''], ['IND-UT-104', debut, 2026.825, 'abrogée le 29/10/2026 : refusée', 'non']];
  $('g-frise').innerHTML = `<div class="ans">${[2025, 2026, 2027, 2028, 2029, 2030, 2031].map(a => `<i style="left:${x(a)}%"></i>${a < 2031 ? `<span style="left:${x(a + .5)}%">${a}</span>` : ''}`).join('')}</div>`
    + fiches.map(([n, a, b, t, c]) => `<div class="f"><b>${n}</b> <span class="${c}">${t}</span><div><i class="${c}" style="left:${x(a)}%;width:${x(b) - x(a)}%"></i></div></div>`).join('')
    + `<div class="projet" style="left:${x(2027.164)}%"><span>projet, 01/03/2027</span></div>`;
}
{
  const noms = { H50: ['Prix du gaz', '51,4 à 77,2 €/MWh PCS'], H33: ['Charge moyenne de la chaudière', '35 à 65 %'], H40: ['Eau de nettoyage', '30 à 50 m³ par jour'], H44: ['Retour des condensats', '50 à 85 %'], H32: ['Température des fumées', '200 à 240 °C'] };
  const max = Math.max(...Object.values(D.sensibles).flat().map(Math.abs));
  const cent = v => (v > 0 ? '+' : '') + nb(Math.round(v / 100) * 100);
  $('g-poids').innerHTML = Object.entries(D.sensibles).map(([h, v]) => {
    const [m, p] = [Math.min(...v), Math.max(...v)];
    return `<div class="p-ligne"><span>${noms[h][0]}<small>${noms[h][1]}</small></span><div><span class="g">${cent(m)} €<i style="--p:${-m / max * 62}%"></i></span><span class="d"><i style="--p:${p / max * 62}%"></i>${cent(p)} €</span></div></div>`;
  }).join('');
}
$('g-hyp').innerHTML = Array.from({ length: 39 }, (_, i) => `<i class="${i < 3 ? 'a' : i < 8 ? 'b' : 'c'}"></i>`).join('');

/* 5. Détail des solutions. */
document.querySelectorAll('#t-solutions button').forEach(b => b.addEventListener('click', () => {
  const ouvert = b.getAttribute('aria-expanded') === 'true';
  b.setAttribute('aria-expanded', !ouvert);
  $(b.getAttribute('aria-controls')).hidden = ouvert;
}));

/* 6. Réglages : lit la combinaison déjà calculée par le moteur. */
{
  const ids = Object.keys(D.reglages), base = D.essais[62][0];
  const dire = { H50: v => `${nb(v, 1)} €/MWh PCS`, H33: v => `${nb(v * 100, v * 1000 % 10 ? 1 : 0)} %`, H40: v => `${nb(v)} m³ par jour` };
  const lire = () => {
    const i = ids.map(h => +$('r-' + h).value);
    const [eco, gaz, co2, prime] = D.essais[i[0] * 25 + i[1] * 5 + i[2]];
    ids.forEach((h, j) => { const t = dire[h](D.reglages[h][i[j]]); $('o-' + h).textContent = t; $('r-' + h).setAttribute('aria-valuetext', t); });
    $('e-eco').textContent = environ(eco) + ' €';
    const e = Math.round((eco - base) / 100) * 100;
    $('e-ecart').textContent = i.every(x => x === 2) ? 'Cas de base' : `${e > 0 ? '+' : ''}${nb(e)} € par rapport au cas de base`;
    $('e-barre').style.width = eco / REGLE * 100 + '%';
    $('e-gaz').textContent = `${nb(gaz)} MWh PCI/an`; $('e-co2').textContent = `${nb(co2)} t/an`; $('e-prime').textContent = `${environ(prime)} €`;
  };
  $('reglages').addEventListener('input', lire);
  $('reglages').addEventListener('submit', e => e.preventDefault());
  $('reglages').addEventListener('reset', () => setTimeout(lire));
  lire();
}

dessiner($('g-strates'), l => l < 700 ? 460 : 470, strates);
dessiner($('g-rampe'), l => l < 640 ? 340 : 480, rampe);
dessiner($('g-regle'), () => 150, regle);
}
