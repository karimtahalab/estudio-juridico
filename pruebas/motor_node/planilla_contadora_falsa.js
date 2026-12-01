// La planilla de la contadora INVENTADA (la forma de la real, números y fechas de mentira): la usan datos_fact.js y probar_anotar_motor.js.
// armar(m, esc) → { L: lo que devolvería factLeer_(), porPersona }   ·   esc: 'normal' | 'todos_llenos' | 'sin_app'
module.exports = function armar(m, esc) {
  const H = m.FACT_ARCA_.topes;
  // Lo facturado en el año por cada pestaña, en el orden de FACT_CFG_.hojas (inventado). Con el tope de la H: una persona se pasó,
  // otra queda al límite, otra cerca y el resto con margen.
  let TOT = [52300000, 9800000, 44150000, 58730000, 30420000, 51890000, 19640000, 76980000, 83410000, 12260000];
  if (esc === 'todos_llenos') TOT = TOT.map(() => 80500000);
  const hojas = m.FACT_CFG_.hojas;
  const L = {};
  L[m.FACT_CFG_.categorias] = [['CATEGORIA', 'INGRESOS BRUTOS', 'COSTO MENSUAL', 'ACLARACION']].concat(Object.keys(H).sort().map((c, i) => [c, H[c], 26600 + i * 31500, 'SIN JUBILACION NI OBRA SOCIAL']));
  const meses = ['ENERO', 'FEBRERO', 'MARZO', 'ABRIL', 'MAYO', 'JUNIO', 'JULIO', 'AGOSTO', 'SEPTIEMBRE', 'OCTUBRE', 'NOVIEMBRE', 'DICIEMBRE'];
  const porPersona = {};
  hojas.forEach((h, n) => {
    const tot = TOT[n] || 0, filas = [['FECHA', 'TIPO', 'PUNTO DE VENTA', 'MONEDA', 'IMP. TOTAL']];
    // Diez meses (enero a octubre), con pesos distintos por mes; dos comprobantes por mes
    const pesos = [6, 8, 9, 10, 11, 9, 12, 10, 12, 13], suma = pesos.reduce((a, b) => a + b, 0);
    let acum = 0;
    const pm = (porPersona[h.persona] = porPersona[h.persona] || [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]);
    pesos.forEach((p, i) => {
      const delMes = i === 9 ? tot - acum : Math.round(tot * p / suma / 1000) * 1000; acum += delMes;
      const a = Math.round(delMes * 0.6), b = delMes - a;
      filas.push([('0' + (5 + i % 3)).slice(-2) + '/' + ('0' + (i + 1)).slice(-2) + '/2026', 'FACTURA C', 1, 'PESOS', a]);
      filas.push([(i === 9 ? '31' : '2' + (i % 8)) + '/' + ('0' + (i + 1)).slice(-2) + '/2026', 'FACTURA C', 1, 'PESOS', b]);
      pm[i] += delMes;
    });
    L[h.hoja] = filas;
  });
  L[m.FACT_CFG_.resumen] = [['CONTRIBUYENTE'].concat(meses, ['TOTAL A LA FECHA', 'LIMITE CAT ACTUAL', 'LIMITE PARA QUEDAR EN LA H'])].concat(
    Object.keys(porPersona).map(p => { const t = porPersona[p].reduce((a, b) => a + b, 0); return [p].concat(porPersona[p], [t, H.G, H.H - t]); }), [['']]);
  return { L: L, porPersona: porPersona };
};
