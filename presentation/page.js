/* Graphiques et réglages de la page. Les résultats viennent de donnees.js, écrit par le moteur. */
{
const D = window.DONNEES;
const $ = id => document.getElementById(id);
const nb = (x, n = 0) => { const [e, d] = Math.abs(x).toFixed(n).split('.'); return (x < 0 ? '−' : '') + e.replace(/\B(?=(\d{3})+$)/g, '\u202f') + (d ? ',' + d : ''); };
const environ = x => { const p = 10 ** (Math.floor(Math.log10(Math.abs(x))) - 2); return nb(Math.round(x / p) * p); };
const el = (nom, a, texte) => `<${nom} ${Object.entries(a).map(([k, v]) => `${k}="${v}"`).join(' ')}>${texte ?? ''}</${nom}>`;
const texte = (x, y, t, a = {}) => el('text', { x, y, 'font-size': 16, ...a }, t);
const ligne = (d, a = {}) => el('path', { d, fill: 'none', stroke: 'currentColor', 'stroke-width': 2, ...a });

/* 1. Température de l'eau, étape par étape : redessiné à la largeur réelle, donc sans texte étiré. */
function rampe(svg) {
  const l = svg.clientWidth, petit = l < 560, h = petit ? 330 : 390, g = 34, bas = 50;
  const total = D.etages.reduce((a, e) => a + e.energie, 0), TS = D.source;
  const X = q => g + q / total * (l - g), Y = T => 20 + (70 - T) / 70 * (h - bas - 20);
  const noms = ['Échangeur', 'PAC', petit ? 'Vapeur' : 'Vapeur existante'], fonds = ['var(--bleu)', 'var(--clair)', 'var(--gris)'];
  let s = '', q = 0;
  D.etages.forEach((e, i) => {
    const a = X(q), b = X(q + e.energie);
    s += el('path', { d: `M${a} ${Y(0)}V${Y(e.de)}L${b} ${Y(e.a)}V${Y(0)}Z`, fill: fonds[i] });
    s += texte(a + 2, h - 26, noms[i], { 'font-weight': 600 }) + texte(a + 2, h - 6, `${nb(e.energie)} MWh/an`, { 'font-size': 15, style: 'fill:var(--mute)' });
    q += e.energie;
  });
  s += [0, 20, 40, 60].map(T => texte(g - 8, Y(T) + 5, T, { 'text-anchor': 'end', 'font-size': 14, style: 'fill:var(--mute)' })).join('') + texte(0, 10, '°C', { 'font-size': 14, style: 'fill:var(--mute)' });
  s += ligne(`M${g} ${Y(0)}H${l}`, { 'stroke-width': 1 }) + ligne(`M${g} ${Y(TS)}H${l}`, { 'stroke-dasharray': '7 5' });
  s += texte(g + 6, Y(TS) - 9, petit ? `Source : ${TS} °C` : `Eau du groupe froid : ${TS} °C`);
  q = 0;
  s += ligne(D.etages.map((e, i) => { const d = `${i ? 'L' : 'M'}${X(q)} ${Y(e.de)}L${X(q + e.energie)} ${Y(e.a)}`; q += e.energie; return d; }).join(''), { 'stroke-width': 3 });
  const [a, b, c] = D.etages, q1 = a.energie, q2 = q1 + b.energie;
  [[0, a.de, 2, petit ? -32 : -24, 'start'], [q1, a.a, -8, petit ? 48 : 34, 'end'], [q2, b.a, -4, -12, 'end'], [total, c.a, 0, -12, 'end']]
    .forEach(([x, T, dx, dy, ancre], i) => { s += texte(X(x) + dx, Y(T) + dy, `${T} °C`, { 'font-weight': 700, 'font-size': 18, 'text-anchor': ancre, ...(i === 1 ? { style: 'fill:var(--bg)' } : {}) }); });
  svg.setAttribute('viewBox', `0 0 ${l} ${h}`);
  svg.innerHTML = s;
}
{
  const svg = $('g-rampe');
  let avant = 0;
  const taille = new ResizeObserver(() => { if (svg.clientWidth && svg.clientWidth !== avant) { avant = svg.clientWidth; rampe(svg); } });
  taille.observe(svg);
}

/* 2. Données qui changent le plus l'économie. */
{
  const noms = { H50: ['Prix du gaz', '51,4 à 77,2 €/MWh PCS'], H33: ['Charge moyenne de la chaudière', '35 à 65 %'], H40: ['Eau de nettoyage, hors vestiaires', '30 à 50 m³ par jour'], H44: ['Retour des condensats', '50 à 85 %'], H32: ['Température des fumées', '200 à 240 °C'] };
  const max = Math.max(...Object.values(D.sensibles).flat().map(Math.abs));
  const cent = v => (v > 0 ? '+' : '') + nb(Math.round(v / 100) * 100);
  $('g-poids').innerHTML = Object.entries(D.sensibles).map(([h, v]) => {
    const [m, p] = [Math.min(...v), Math.max(...v)];
    return `<div class="p-ligne"><span>${noms[h][0]}<small>${noms[h][1]}</small></span><div><span class="g">${cent(m)} €<i style="--p:${-m / max * 58}%"></i></span><span class="d"><i style="--p:${p / max * 58}%"></i>${cent(p)} €</span></div></div>`;
  }).join('');
}

/* 3. Réglages : lit la combinaison déjà calculée par le moteur. */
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
    $('e-gaz').textContent = `${nb(gaz)} MWh PCI/an`; $('e-co2').textContent = `${nb(co2)} t/an`; $('e-prime').textContent = `${environ(prime)} €`;
  };
  $('reglages').addEventListener('input', lire);
  $('reglages').addEventListener('submit', e => e.preventDefault());
  $('reglages').addEventListener('reset', () => setTimeout(lire));
  lire();
}

/* 4. Titres des colonnes repris dans les cellules sur téléphone ; section en cours dans le sommaire. */
document.querySelectorAll('table').forEach(t => {
  const titres = [...t.tHead.rows[0].cells].map(c => c.innerText.replace(/\s+/g, ' '));
  t.querySelectorAll('tbody tr,tfoot tr').forEach(r => [...r.cells].forEach((c, i) => { if (i) c.dataset.l = titres[i]; }));
});
{
  const liens = [...document.querySelectorAll('nav a')], sections = liens.map(a => document.querySelector(a.hash));
  const suivre = () => {
    const fin = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    const i = fin ? sections.length - 1 : sections.findLastIndex(s => s.getBoundingClientRect().top < innerHeight * .35);
    liens.forEach((a, j) => j === i ? a.setAttribute('aria-current', 'true') : a.removeAttribute('aria-current'));
  };
  addEventListener('scroll', suivre, { passive: true });
  suivre();
}
}
