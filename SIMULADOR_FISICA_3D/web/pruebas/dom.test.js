// Pruebas de la versión web del simulador.
// Ejecutar con:  node web/pruebas/dom.test.js
// (o desde la carpeta del proyecto: bash scripts/probar_web.sh)
const fs = require('fs');
const vm = require('vm');

const html = fs.readFileSync(require('path').join(__dirname, '..', 'index.html'), 'utf8');
const script = html.split('<script>')[1].split('</script>')[0];

// --- ids reales del documento (para detectar typos) ---
const ids = [...html.matchAll(/id="([^"]+)"/g)].map((m) => m[1]);
const valores = { masa: '2', v0: '3', aconf: '0', fuerza: '4', gravedad: '9.81', tiempo: '5', altura: '10', ritmo: '1' };

let llamadasContexto = 0;
const ctxFalso = new Proxy({}, {
  get(t, prop) {
    if (prop === 'createLinearGradient' || prop === 'createRadialGradient') return () => ({ addColorStop() {} });
    if (prop === 'measureText') return () => ({ width: 12 });
    if (prop === 'canvas') return { width: 600, height: 400 };
    if (prop in t) return t[prop];
    return () => { llamadasContexto++; };
  },
  set(t, prop, v) { t[prop] = v; return true; },
});

function crearElemento(id) {
  const el = {
    id, value: valores[id] ?? '', textContent: '', innerHTML: '', disabled: false,
    className: '', width: 0, height: 0, clientWidth: 640, clientHeight: 430,
    dataset: {}, style: {}, _handlers: {},
    classList: {
      _c: new Set(),
      add(c) { this._c.add(c); },
      remove(c) { this._c.delete(c); },
      contains(c) { return this._c.has(c); },
    },
    addEventListener(tipo, fn) { (this._handlers[tipo] = this._handlers[tipo] || []).push(fn); },
    removeEventListener() {},
    dispatch(tipo, ev) { (this._handlers[tipo] || []).forEach((f) => f(ev || { target: this })); },
    querySelectorAll() { return []; },
    querySelector() { return null; },
    appendChild() {}, removeChild() {},
    getContext() { return ctxFalso; },
    setPointerCapture() {}, focus() {},
    click() { this.dispatch('click'); },
  };
  return el;
}

const elementos = new Map();
ids.forEach((id) => elementos.set(id, crearElemento(id)));
['r-t', 'r-x', 'r-y', 'r-vx', 'r-vy', 'r-v', 'r-ax', 'r-g', 'r-f', 'r-ec', 'r-estado', 'r-detalle',
 'ritmo-valor', 'filas-historial', 'comparacion', 'nota-historial', 'escena',
 'g-xt', 'g-ht', 'g-vxt', 'g-vyt', 'g-at',
 'escena-caida', 'caida-datos', 'btn-caida', 'error-caida', 'c-detalle',
 'c-ligera', 'c-pesada', 'c-diametro', 'c-cd', 'c-rho'].forEach((id) => {
  if (!elementos.has(id)) throw new Error('Falta el id en el HTML: ' + id);
});

const presets = ['taller', 'libre', 'diez', 'cero'].map((n) => {
  const b = crearElemento('preset-' + n);
  b.dataset.preset = n;
  return b;
});

const documento = {
  body: crearElemento('body'),
  getElementById(id) {
    if (!elementos.has(id)) throw new Error('getElementById de un id inexistente: ' + id);
    return elementos.get(id);
  },
  querySelectorAll(sel) { return sel === '[data-preset]' ? presets : []; },
  createElement(tag) { return crearElemento(tag); },
};

let rafPendiente = null;
const contexto = {
  document: documento,
  window: { devicePixelRatio: 1, addEventListener() {}, innerWidth: 1400, innerHeight: 900 },
  requestAnimationFrame(fn) { rafPendiente = fn; return 1; },
  console, Math, Number, Object, Array, JSON, String, Error, Set, Map, isNaN, parseFloat, parseInt,
  Blob: class { constructor(partes) { this.partes = partes; } },
  URL: { createObjectURL: () => 'blob:falso', revokeObjectURL() {} },
  HTMLInputElement: class {},
  setTimeout, clearTimeout,
};
contexto.globalThis = contexto;
vm.createContext(contexto);

let fallos = 0, total = 0;
const es = (nombre, cond, detalle) => {
  total++;
  if (cond) console.log('  ok    ' + nombre);
  else { fallos++; console.log('  FALLO ' + nombre + (detalle ? ' -> ' + detalle : '')); }
};

try {
  vm.runInContext(script, contexto, { filename: 'simulador.js' });
  es('el script carga sin errores', true);
} catch (e) {
  console.log('  FALLO al cargar: ' + e.message + '\n' + e.stack);
  process.exit(1);
}

const E = vm.runInContext('E', contexto);
const txt = (id) => {
  const el = elementos.get(id);
  return (el.innerHTML || '') + (el.textContent || '');
};
const htmlDe = (id) => elementos.get(id).innerHTML;

console.log('\n== Estado inicial ==');
es('simulación preparada', !!E.sim);
es('detalle con impacto previsto', txt('r-detalle').includes('Impacto previsto'), txt('r-detalle'));
es('estado inicial', txt('r-estado') === 'Listo para iniciar', txt('r-estado'));
es('pausar deshabilitado', elementos.get('btn-pausar').disabled === true);
es('escena dibujada', llamadasContexto > 20, 'llamadas=' + llamadasContexto);

console.log('\n== Iniciar y avanzar la animación ==');
elementos.get('btn-iniciar').dispatch('click');
es('corriendo tras Iniciar', E.corriendo === true);

let ts = 0;
for (let i = 0; i < 140; i++) { ts += 16; contexto.bucle(ts); }
es('simulación terminada', E.terminado === true, 't=' + E.t);
es('t final = 1,428', txt('r-t').startsWith('1,42'), txt('r-t'));
es('x final', txt('r-x').startsWith('6,32'), txt('r-x'));
es('altura final', txt('r-y').startsWith('0,000'), txt('r-y'));
es('rapidez final', txt('r-v').startsWith('15,18'), txt('r-v'));
es('Ec final', txt('r-ec').startsWith('230,4'), txt('r-ec'));
es('estado impacto', txt('r-estado').includes('Impacto'), txt('r-estado'));

console.log('\n== Historial ==');
es('un experimento registrado', E.historial.length === 1, 'n=' + E.historial.length);
const fila = htmlDe('filas-historial');
es('la tabla tiene la fila', fila.includes('<td>1</td>'), fila.slice(0, 120));
es('masa 2,00 en la tabla', fila.includes('2,00'));
es('x 6,32 en la tabla', fila.includes('6,32'));
es('rapidez 15,18 en la tabla', fila.includes('15,18'));
es('8 columnas + comparar', (fila.match(/<td/g) || []).length === 9, 'tds=' + (fila.match(/<td/g) || []).length);

console.log('\n== Controles de pausa y reinicio ==');
elementos.get('btn-iniciar').dispatch('click');
for (let i = 0; i < 20; i++) { ts += 16; contexto.bucle(ts); }
elementos.get('btn-pausar').dispatch('click');
const tPausa = E.t;
for (let i = 0; i < 20; i++) { ts += 16; contexto.bucle(ts); }
es('el tiempo no avanza en pausa', Math.abs(E.t - tPausa) < 1e-9, E.t + ' vs ' + tPausa);
es('estado pausado', txt('r-estado') === 'Pausado', txt('r-estado'));
elementos.get('btn-reanudar').dispatch('click');
for (let i = 0; i < 20; i++) { ts += 16; contexto.bucle(ts); }
es('el tiempo avanza al reanudar', E.t > tPausa, E.t + ' vs ' + tPausa);

elementos.get('btn-reiniciar').dispatch('click');
es('reiniciar vuelve a t=0', E.t === 0);
es('reiniciar limpia el rastro', E.rastro.length === 0);
elementos.get('btn-limpiar').dispatch('click');
es('limpiar trayectoria no falla', E.rastro.length === 0);

console.log('\n== Comparación 2 kg vs 10 kg ==');
elementos.get('btn-comparar-masas').dispatch('click');
es('dos experimentos nuevos', E.historial.length === 3, 'n=' + E.historial.length);
const masas = E.historial.slice(-2).map((h) => h.p.masa);
es('masas 2 y 10', masas[0] === 2 && masas[1] === 10, JSON.stringify(masas));
const axs = E.historial.slice(-2).map((h) => h.ax);
es('aceleraciones 2 y 0,4', Math.abs(axs[0] - 2) < 1e-9 && Math.abs(axs[1] - 0.4) < 1e-9, JSON.stringify(axs));
es('comparación visible', elementos.get('comparacion').classList.contains('visible'));
es('la comparación menciona aceleración', htmlDe('comparacion').includes('aceleración'));

console.log('\n== Caída comparada: pesado vs ligero ==');
elementos.get('c-ligera').value = '0.05';
elementos.get('c-pesada').value = '10';
elementos.get('c-diametro').value = '0.30';
elementos.get('c-cd').value = '0.47';
elementos.get('c-rho').value = '1.225';
elementos.get('altura').value = '10';
elementos.get('tiempo').value = '20';
elementos.get('tiempo').dispatch('input');
const nAntes = E.historial.length;
elementos.get('btn-caida').dispatch('click');
const caida = vm.runInContext('C', contexto);
es('hay dos simulaciones de caída', !!caida.ligero && !!caida.pesado);
es('se añaden al historial', E.historial.length === nAntes + 2, 'n=' + E.historial.length);
es('las dos filas quedan seleccionadas', E.seleccion.length === 2, JSON.stringify(E.seleccion));
es('el ligero tarda más', caida.ligero.tFinal > caida.pesado.tFinal + 0.5,
   caida.ligero.tFinal.toFixed(2) + ' vs ' + caida.pesado.tFinal.toFixed(2));
const datos = htmlDe('caida-datos');
es('la tabla muestra las dos masas', datos.includes('0,05') && datos.includes('10,00'), datos.slice(0, 100));
es('la tabla trae la velocidad límite', datos.includes('Velocidad límite'));
es('menciona que el pesado llega antes', datos.includes('antes') || datos.includes('Cayendo'), datos.slice(-160));
es('la animación se activa', caida.activa === true || caida.t > 0);
for (let i = 0; i < 200; i++) { ts += 16; contexto.bucle(ts); }
es('la animación termina', caida.activa === false);
es('el tiempo de la caída llega al final', Math.abs(caida.t - caida.fin) < 1e-9,
   caida.t + ' vs ' + caida.fin);
es('el resumen final explica la diferencia', htmlDe('caida-datos').includes('llega'),
   htmlDe('caida-datos').slice(-200));

console.log('\n== Validación de la caída comparada ==');
elementos.get('c-ligera').value = '0';
elementos.get('btn-caida').dispatch('click');
es('masa ligera 0 rechazada', htmlDe('error-caida').includes('ligero') || txt('error-caida').includes('ligero'),
   htmlDe('error-caida') + txt('error-caida'));
elementos.get('c-ligera').value = '0.05';
elementos.get('c-pesada').value = '0.01';
elementos.get('btn-caida').dispatch('click');
es('pesada menor que ligera rechazada', htmlDe('error-caida').includes('mayor'), htmlDe('error-caida'));
elementos.get('c-pesada').value = '10';
elementos.get('c-diametro').value = '0';
elementos.get('btn-caida').dispatch('click');
es('diámetro 0 rechazado', htmlDe('error-caida').includes('diámetro'), htmlDe('error-caida'));
elementos.get('c-diametro').value = '0.30';
elementos.get('btn-caida').dispatch('click');
es('vuelve a comparar sin error', !htmlDe('error-caida').includes('diámetro'));

console.log('\n== Presets y validación ==');
presets.find((b) => b.dataset.preset === 'libre').dispatch('click');
es('preset caída libre aplicado', elementos.get('altura').value === '20');
elementos.get('masa').value = '0';
elementos.get('masa').dispatch('input');
es('error de masa visible', htmlDe('error-masa').length > 0 || txt('error-masa').length > 0,
   txt('error-masa'));
elementos.get('btn-iniciar').dispatch('click');
es('no inicia con masa 0', E.corriendo === false);
es('avisa del error', txt('r-estado').includes('Revise'), txt('r-estado'));

elementos.get('masa').value = '2';
elementos.get('masa').dispatch('input');
es('el error se limpia', txt('error-masa') === '', txt('error-masa'));

console.log('\n== CSV ==');
let csvOk = true;
try { elementos.get('btn-csv').dispatch('click'); } catch (e) { csvOk = false; console.log(e.message); }
es('CSV se genera sin errores', csvOk);
es('nota de exportación', txt('nota-historial').includes('CSV'), txt('nota-historial'));

console.log('\n== Limpiar historial ==');
elementos.get('btn-borrar').dispatch('click');
es('historial vacío', E.historial.length === 0);
es('tabla vacía con mensaje', htmlDe('filas-historial').includes('no hay experimentos'));

console.log('\nRESULTADO: ' + (total - fallos) + '/' + total + ' comprobaciones correctas');
process.exit(fallos ? 1 : 0);
