// Pruebas de la versión web del simulador.
// Ejecutar con:  node web/pruebas/motor.test.js
// (o desde la carpeta del proyecto: bash scripts/probar_web.sh)
const fs = require('fs');
const vm = require('vm');

const html = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8');
const motor = html.split('/* MOTOR-INICIO */')[1].split('/* MOTOR-FIN */')[0];
const ctx = vm.createContext({ Math, Number, Object });
vm.runInContext(motor + '\n;globalThis.M = {validarParametros, crearSimulacion, muestraEn, estadoEn};', ctx);
const M = ctx.M;

let fallos = 0, total = 0;
function cerca(nombre, obtenido, esperado, tol) {
  total++;
  const ok = Math.abs(obtenido - esperado) <= tol;
  if (!ok) { fallos++; console.log('  FALLO ' + nombre + ': ' + obtenido + ' != ' + esperado); }
  else console.log('  ok    ' + nombre + ': ' + obtenido.toFixed(4));
}
function es(nombre, condicion, detalle) {
  total++;
  if (condicion) console.log('  ok    ' + nombre);
  else { fallos++; console.log('  FALLO ' + nombre + ' ' + (detalle || '')); }
}

const base = (o) => Object.assign({ masa: 2, v0: 3, aConfig: 0, fuerza: 4, gravedad: 9.81, tiempo: 5, altura: 10 }, o || {});

console.log('\n== Experimento 1 (m=2, v0=3, F=4, h=10) ==');
let p = base();
let s = M.crearSimulacion(p);
cerca('ax', s.ax, 2.0, 1e-9);
cerca('t impacto', s.tVuelo, 1.42784, 1e-4);
cerca('x final', s.ultimo.x, 6.3221, 2e-3);
cerca('vx final', s.ultimo.vx, 5.8557, 2e-3);
cerca('vy final', s.ultimo.vy, -14.0066, 2e-3);
cerca('|v| final', s.ultimo.v, 15.1816, 2e-2);
cerca('Ec final', s.energiaCineticaFinal, 230.48, 0.5);
es('marca impacto', s.hayImpacto === true);

console.log('\n== Experimento 2 (m=10) ==');
s = M.crearSimulacion(base({ masa: 10 }));
cerca('ax', s.ax, 0.4, 1e-9);
cerca('x final', s.ultimo.x, 4.6913, 2e-3);
cerca('|v| final', s.ultimo.v, 14.4552, 2e-2);
cerca('Ec final', s.energiaCineticaFinal, 1044.77, 2.0);

console.log('\n== Caida libre desde 20 m ==');
s = M.crearSimulacion(base({ v0: 0, fuerza: 0, altura: 20 }));
cerca('t caida', s.tVuelo, 2.0193, 1e-4);
cerca('|v| impacto', s.ultimo.v, 19.8091, 1e-3);
cerca('Ec', s.energiaCineticaFinal, 392.40, 0.05);
cerca('y final', s.ultimo.y, 0, 1e-9);

console.log('\n== Instante t = 1 s (Exp. 1) ==');
const m1 = M.muestraEn(p, 2.0, 1);
cerca('x(1)', m1.x, 4.0, 1e-9);
cerca('y(1)', m1.y, 5.095, 1e-6);
cerca('vx(1)', m1.vx, 5.0, 1e-9);
cerca('vy(1)', m1.vy, -9.81, 1e-9);
cerca('|v|(1)', m1.v, 11.01073, 1e-3);
cerca('Ec(1)', 0.5 * 2 * m1.v * m1.v, 121.236, 1e-3);

console.log('\n== No atravesar el suelo ==');
s = M.crearSimulacion(base({ tiempo: 10 }));
const fuera = M.muestraEn(p, 2.0, 9.9);
es('y nunca negativa', fuera.y === 0, 'y=' + fuera.y);
cerca('x congelado tras impacto', fuera.x, s.ultimo.x, 1e-9);

console.log('\n== Fuerza negativa y aceleracion configurada ==');
s = M.crearSimulacion(base({ fuerza: -4 }));
cerca('ax con F negativa', s.ax, -2, 1e-9);
s = M.crearSimulacion(base({ aConfig: 1.5, fuerza: 4 }));
cerca('ax = a + F/m', s.ax, 3.5, 1e-9);

console.log('\n== Validaciones ==');
const v1 = M.validarParametros(base({ masa: 0 }));
es('masa 0 rechazada', !v1.ok && !!v1.errores.masa);
const v2 = M.validarParametros(base({ masa: -2 }));
es('masa negativa rechazada', !v2.ok && !!v2.errores.masa);
const v3 = M.validarParametros(base({ gravedad: 0 }));
es('gravedad 0 rechazada', !v3.ok && !!v3.errores.gravedad);
const v4 = M.validarParametros(base({ tiempo: 0 }));
es('tiempo 0 rechazado', !v4.ok && !!v4.errores.tiempo);
const v5 = M.validarParametros(base({ altura: -3 }));
es('altura negativa rechazada', !v5.ok && !!v5.errores.altura);
const v6 = M.validarParametros(base({ v0: -2, fuerza: -1 }));
es('negativos validos aceptados', v6.ok, JSON.stringify(v6.errores));
const v7 = M.validarParametros(base({ masa: NaN }));
es('texto no numerico rechazado', !v7.ok && !!v7.errores.masa);

console.log('\n== Casos limite ==');
s = M.crearSimulacion(base({ altura: 0 }));
es('altura 0 sin vuelo', s.tFinal === 0 && s.ultimo.y === 0);
es('estado altura 0', M.estadoEn(s, 0).texto.indexOf('altura inicial') >= 0);
s = M.crearSimulacion(base({ tiempo: 0.5 }));
es('tiempo menor que el vuelo', !s.hayImpacto && s.tFinal === 0.5, 'tFinal=' + s.tFinal);
es('estado en el aire', M.estadoEn(s, 0.25).texto === 'En el aire');

console.log('\nRESULTADO: ' + (total - fallos) + '/' + total + ' comprobaciones correctas');
process.exit(fallos ? 1 : 0);
