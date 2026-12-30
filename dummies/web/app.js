'use strict';
const token = location.hash.slice(1) || sessionStorage.token || '';
sessionStorage.token = token;
history.replaceState(null, '', location.pathname);
const $ = s => document.querySelector(s);
let S, tab = 'home', dirty = {}, mods = null, poll = null, wizard = 0, stamp = Date.now();

function h(tag, props, ...kids) {
  const [t, ...cls] = tag.split('.'), e = document.createElement(t);
  if (cls.length) e.className = cls.join(' ');
  for (const [k, v] of Object.entries(props || {})) {
    if (v == null || v === false) continue;
    if (k.startsWith('on')) e.addEventListener(k.slice(2), v); else if (k in e && k !== 'list') e[k] = v; else e.setAttribute(k, v);
  }
  e.append(...kids.flat(9).filter(x => x != null && x !== false));
  return e;
}
async function api(name, body, raw) {
  let r, j;
  try {
    r = await fetch('/api/' + name, {method: body === undefined ? 'GET' : 'POST', headers: {'X-Token': token}, body: raw ? body : body && JSON.stringify(body)});
    j = await r.json();
  } catch { throw Error('The tool is not running any more. Start it again.'); }
  if (!r.ok) throw Error(j.error || 'That did not work.');
  return j;
}
function toast(msg, bad) { const d = h(bad ? 'div.bad' : 'div', {}, msg); $('#toast').append(d); setTimeout(() => d.remove(), bad ? 9000 : 4500); }
const run = fn => async (ev, ...more) => {
  const b = ev?.currentTarget; if (b && b.tagName === 'BUTTON') b.disabled = true;
  try { await fn(ev, ...more); } catch (e) { toast(e.message, true); } finally { if (b) b.disabled = false; }
};
async function saveView(p) { await save(p); S = await api('state'); }
async function save(p) { S.profile = (await api('profile', p)).profile; }
const label = d => d.replace(/\s*\{.*$/, '');
const keyName = k => ({JOY_X: 'X', JOY_Y: 'Y', JOY_Z: 'Z', JOY_RX: 'X rotation', JOY_RY: 'Y rotation', JOY_RZ: 'Z rotation', JOY_SLIDER1: 'slider 1', JOY_SLIDER2: 'slider 2'}[k] || k.replace('JOY_BTN_POV', 'hat ').replace('JOY_BTN', 'button ').replace('_', ' '));
const words_ = a => a.map(x => x.replace(/JOY_\w+/g, keyName)).join(', ') || 'nothing';
function dialog(...kids) { const d = $('#dlg'); d.replaceChildren(...kids.flat(9).filter(Boolean)); if (!d.open) d.showModal(); return d; }
const closeDlg = () => { stopPoll(); $('#dlg').close(); };
function stopPoll() { clearInterval(poll); poll = null; }
function startPoll(fn, ms = 120) { stopPoll(); let busy; poll = setInterval(async () => { if (!$('#dlg').open) return stopPoll(); if (busy) return; busy = 1; const me = poll; try { const j = await api('devices'); if (me === poll) fn(j); } catch (e) { stopPoll(); toast(e.message, true); } busy = 0; }, ms); }

// -- pictures

function compare(img, key) {
  const own = ['a', 'b'].map(s => S.shots.find(f => key && f.startsWith(`${key}.${s}.`)));
  const mine = own[0] && own[1];
  const src = mine ? own.map(f => `/shots/${f}?${stamp}`) : img.slice(0, 2).map(n => `/img/${n}.webp`);
  const [l, r] = [img[2] || 'Without', img[3] || 'With'];
  const box = h('div.cmp', {}, h('img', {src: src[1], alt: r, loading: 'lazy'}), h('img.top', {src: src[0], alt: l, loading: 'lazy'}), h('i'), h('span.l', {}, l), h('span.r', {}, r),
    h('input', {type: 'range', min: 0, max: 100, value: 50, 'aria-label': `Compare ${l} with ${r}`, oninput: e => box.style.setProperty('--x', e.target.value + '%')}));
  const zoom = h('button', {onclick: () => { const on = box.classList.toggle('zoom'); zoom.textContent = on ? 'Whole picture' : 'Zoom in'; }}, 'Zoom in');
  if (!mine && ['dlss_quality', 'dlss_perf', 'dlss_ultra', 'aa_off', 'msaa2', 'sharpened'].includes(img[0]) || ['dlss_perf', 'dlss_quality'].includes(img[1])) zoom.click();
  return h('div', {}, box, h('div', {style: 'margin:8px 0'}, zoom), h('p.small.soft', {}, mine ? 'Your own DCS screenshots. Drag to compare.' : 'Drag to compare. This is our own drawing of the effect, not a DCS screenshot.'));
}
function shots(s) {
  const pick = slot => h('input', {type: 'file', accept: 'image/png,image/jpeg', onchange: run(async e => {
    const f = e.target.files[0]; if (!f) return;
    await api(`shot?key=${encodeURIComponent(s.key)}&slot=${slot}`, f, true); S = await api('state'); stamp = Date.now(); toast('Picture saved.'); picture(s);
  })});
  return h('details', {}, h('summary', {}, 'Use my own DCS screenshots'), h('p.small', {}, 'In DCS press Print Screen, change the setting, and take the same view again. They land in Saved Games\\DCS\\ScreenShots.'),
    h('div.row', {}, h('label', {}, 'Left: ', pick('a')), h('label', {}, 'Right: ', pick('b'))));
}
function picture(s) {
  dialog(h('div.row', {}, h('h2.grow', {style: 'margin:0'}, s.name), h('button', {onclick: closeDlg}, 'Close')), h('p', {}, s.what), compare(s.img, s.key), shots(s));
}
function term(name) {
  const g = S.glossary.find(x => x.term === name);
  dialog(h('div.row', {}, h('h2.grow', {style: 'margin:0'}, g.term), h('button', {onclick: closeDlg}, 'Close')), h('p.soft', {}, g.long), h('p', {}, g.text), g.img && compare(g.img));
}

// -- graphics

const shown = (s, v) => v == null ? 'not set' : s.options ? (s.options.find(o => o[0] === v) || [0, String(v)])[1] : String(+(+v).toFixed(2));
const val = k => k in dirty ? dirty[k] : S.values[k];
function setVal(k, v) { if (v === S.values[k]) delete dirty[k]; else dirty[k] = v; render(true); }
const COLOR = {none: 'i0', low: 'i1', gain: 'i0', 'big gain': 'i0', medium: 'i2', high: 'i3', 'very high': 'i3'};
function impact(s) {
  return h('div.imp', {}, ['Graphics card', 'Processor', 'Video memory'].map((n, i) => { const w = S.impact[s.key][i]; return h('span', {}, n + ': ', h('b.' + COLOR[w], {}, w)); }));
}
function control(s) {
  const v = val(s.key);
  if (s.options) {
    const known = s.options.some(o => o[0] === v);
    return h('select', {id: 'c-' + s.key, 'aria-label': s.name, onchange: e => setVal(s.key, s.options[e.target.value][0])}, !known && h('option', {selected: true, disabled: true}, shown(s, v)), s.options.map((o, i) => h('option', {value: i, selected: o[0] === v}, o[1])));
  }
  const out = h('output', {}, shown(s, v));
  return h('label', {}, h('input', {id: 'c-' + s.key, type: 'range', min: s.range[0], max: s.range[1], step: s.range[2], value: v ?? s.range[0], 'aria-label': s.name,
    oninput: e => out.textContent = shown(s, +e.target.value), onchange: e => setVal(s.key, +e.target.value)}), out);
}
const VIEWS = [['monitor', 'Screen', 'You look around with a hat or the mouse.'], ['track', 'Screen with head tracking', 'TrackIR, opentrack or another infrared tracker.'], ['vr', 'VR headset', 'Pick your headset below.']];
const RES = [[1920, 1080, 'Full HD'], [2560, 1080, 'ultrawide'], [2560, 1440, 'QHD'], [3440, 1440, 'ultrawide'], [3840, 1600, 'ultrawide'], [3840, 2160, '4K'], [5120, 1440, 'super ultrawide'], [5120, 2160, '5K2K'], [5760, 1080, 'three screens'], [7680, 1440, 'three screens'], [7680, 2160, 'dual 4K']];
const RATES = [60, 75, 100, 120, 144, 165, 180, 240, 360];
function pick(title, opts, cur, fn) {
  return h('label', {}, h('div.small.soft', {}, title), h('select', {id: 'p-' + title, onchange: run(async e => { await fn(opts[e.target.selectedIndex][0]); })}, opts.map(([v, t]) => h('option', {selected: String(v) === String(cur)}, t))));
}
function displayPicker() {
  const p = S.profile, v = S.view, set = async x => { await saveView(x); render(true); };
  const cards = h('div.choices', {}, VIEWS.map(([k, n, t]) => h('button.choice' + (p.display === k ? '.on' : ''), {'aria-pressed': p.display === k, onclick: run(() => set({display: k}))}, h('b', {}, n), t)));
  if (p.display === 'vr') {
    const names = [['', 'Choose your headset'], ...Object.keys(S.headsets).map(n => [n, n]), ['Other', 'Another headset']], other = p.headset === 'Other', own = p.headset_own || {w: 2160, h: 2160};
    const num = (t, k) => h('label', {}, h('div.small.soft', {}, t), h('input', {type: 'text', id: 'own-' + k, size: 6, value: own[k], onchange: run(e => set({headset_own: {...own, [k]: Math.round(+e.target.value) || 0}}))}));
    return h('div', {}, cards, h('div.row', {style: 'align-items:end;margin-bottom:12px'}, pick('Headset', names, p.headset, x => set({headset: x, headset_hz: 0})),
      other && [num('Pixels wide, per eye', 'w'), num('Pixels high, per eye', 'h')],
      p.headset && pick('Refresh rate', (v.rates.length ? v.rates : [60, 72, 75, 80, 90, 100, 120, 144]).map(x => [x, x + ' Hz']), v.hz, x => set({headset_hz: x})),
      p.headset && h('span.small.soft', {}, `${v.w}×${v.h} per eye. Use the refresh rate that is set in your headset software.`)));
  }
  const res = RES.map(([w, hh, n]) => [`${w}x${hh}`, `${w}×${hh} (${n})`]), cur = `${v.w}x${v.h}`, rates = [...new Set([...RATES, v.hz])].sort((a, b) => a - b);
  if (!res.some(r => r[0] === cur)) res.unshift([cur, `${v.w}×${v.h}`]);
  const scr = x => set({screen: {w: v.w, h: v.h, hz: v.hz, ...x}});
  return h('div', {}, cards, h('div.row', {style: 'align-items:end;margin-bottom:12px'}, pick('Resolution', res, cur, x => { const [w, hh] = x.split('x').map(Number); return scr({w, h: hh}); }), pick('Refresh rate', rates.map(x => [x, x + ' Hz']), v.hz, x => scr({hz: x})),
    h('span.small.soft', {}, v.chosen ? 'Your choice.' : 'Read from this PC. Change it if you play on another screen.')));
}
function workload() {
  const v = S.view, more = x => x > 1.04 ? `${x.toFixed(1)} times the work` : x < .96 ? `${Math.round((1 - x) * 100)}% less work` : 'about the same';
  if (v.kind === 'vr' && !v.chosen) return h('div.card.tip', {}, 'Choose your headset, so that the costs below fit it.');
  const what = v.kind === 'vr' ? `${v.name === 'Other' ? 'your headset' : v.name} at ${v.hz} Hz` : `${v.w}×${v.h} at ${v.hz} Hz`;
  return h('div.card', {}, h('h3', {}, `What ${what} asks of your PC`),
    h('p', {style: 'margin-top:6px'}, `Aim for ${v.fps} frames per second. That gives ${v.ms} ms for each frame, and ${v.load.toFixed(1)} times the work of 2560×1440 at 60 frames. The costs on this page are worked out for that.`, v.kind === 'vr' && v.fps < v.hz ? ' The headset fills in every second frame.' : ''),
    v.alternatives.length > 0 && h('details', {}, h('summary', {}, 'Compare with another choice'), h('table', {}, v.alternatives.map(a => h('tr', {}, h('td', {}, a.name), h('td', {}, more(a.times)))))),
    h('details', {}, h('summary', {}, h('b', {}, v.kind === 'vr' ? 'Tips for VR' : v.kind === 'track' ? 'Tips for head tracking' : 'Tips for playing on a screen')), h('ul', {}, v.tips.map(t => h('li', {}, t)))),
    !v.card_known && h('p.small.soft', {style: 'margin-top:8px'}, 'We do not know your graphics card by name, so its strength is a guess from its memory.'));
}
const goalWords = {smooth: ['Smooth', 'Speed first. Best for VR, dogfights and busy servers.'], balanced: ['Balanced', 'The best place to start.'], pretty: ['Pretty', 'Looks first. For screenshots and quiet flights.']};
function graphics() {
  if (!S.values) return [h('h1', {}, 'Graphics'), h('div.card.tip', {}, S.options_error)];
  const p = S.profile, rec = S.recommend, hw = S.hardware;
  const off = S.settings.filter(s => s.key in rec && rec[s.key] !== val(s.key));
  const cost = s => S.impact[s.key].slice(0, 2).reduce((n, w) => n + Math.max(0, ['none', 'low', 'medium', 'high', 'very high'].indexOf(w)), 0);
  const heavy = [...S.settings].filter(s => s.group !== 'VR' && s.key !== 'graphics.DLSS_PerfQuality').sort((a, b) => cost(b) - cost(a)).slice(0, 8);
  const groups = [...new Set(S.settings.map(s => s.group))].filter(g => g !== 'VR' || p.display === 'vr');
  return [h('h1', {}, 'Graphics'),
    h('p', {}, `Your PC: ${hw.gpu || 'unknown graphics card'}${hw.vram ? `, ${hw.vram} GB video memory` : ''}, ${hw.ram || '?'} GB memory.`),
    h('h2', {}, 'Your view'), displayPicker(), workload(),
    h('div.card', {}, h('h3', {}, 'What do you want?'),
      h('div.choices', {}, Object.entries(goalWords).map(([k, [n, t]]) => h('button.choice' + (p.goal === k ? '.on' : ''), {'aria-pressed': p.goal === k, onclick: run(async () => { await saveView({goal: k}); render(true); })}, h('b', {}, n), t))),
      h('div.row', {}, h('span.grow'), h('button.main', {disabled: !off.length, onclick: () => { for (const s of off) dirty[s.key] = rec[s.key]; for (const k in dirty) if (dirty[k] === S.values[k]) delete dirty[k]; render(true); }},
          off.length ? `Use our advice (${off.length} changes)` : 'You already follow our advice')),
      h('p.small.soft.gap', {}, 'The advice is a sensible start for this PC and this view, not a measurement. Nothing is saved until you press Save.')),
    S.doctor.length > 0 && h('section', {}, h('h2', {}, 'Worth fixing'), S.doctor.map(d => h('div.card.tip.' + d.level + '.row', {}, h('div.grow', {}, h('h3', {}, d.title), h('span', {}, d.text)),
      d.fix && (Object.entries(d.fix).every(([k, v]) => val(k) === v) ? h('span.i1', {}, 'Ready to save') : h('button', {onclick: () => { for (const k in d.fix) if (d.fix[k] !== S.values[k]) dirty[k] = d.fix[k]; render(true); }}, 'Fix it'))))),
    h('details.card', {}, h('summary', {}, h('b', {}, 'Need more speed? Turn these down first')), h('ol', {}, heavy.map(s => h('li', {}, h('b', {}, s.name), ': ', s.tip)))),
    groups.map(g => h('section', {}, h('h2', {}, g), S.settings.filter(s => s.group === g).map(s => {
      const r = rec[s.key];
      return h('div.card.set' + (s.key in dirty ? '.dirty' : ''), {}, h('div', {}, h('h3', {}, s.name), h('span', {}, s.what), impact(s), h('p.soft', {style: 'margin:0'}, s.tip),
        h('div.row', {style: 'margin-top:8px'}, s.img && h('button', {onclick: () => picture(s)}, 'Show the difference'), s.terms.map(t => h('button.term', {onclick: () => term(t)}, `What is ${t}?`)))),
      h('div.ctl', {}, control(s), r !== undefined && (r === val(s.key) ? h('span.small.i1', {}, 'As advised') : h('button.quiet.small', {onclick: () => setVal(s.key, r)}, `Advice: ${shown(s, r)}`)),
        s.key in dirty && h('span.small', {}, `Now in DCS: ${shown(s, S.values[s.key])}`)));
    }))),
    Object.keys(dirty).length > 0 && h('div#bar', {id: 'bar'}, h('span', {}, `${Object.keys(dirty).length} change${Object.keys(dirty).length > 1 ? 's' : ''} not saved`), h('button', {onclick: () => { dirty = {}; render(true); }}, 'Undo'),
      h('button.main', {onclick: run(async () => { S = await api('options', {changes: dirty}); dirty = {}; toast('Saved. A backup of the old settings was made. Start DCS to see it.'); render(true); })}, 'Save to DCS'))];
}
function seg(opts, cur, fn) { return h('div.seg', {role: 'group'}, opts.map(([v, t]) => h('button' + (v === cur ? '.on' : ''), {'aria-pressed': v === cur, onclick: run(() => fn(v))}, t))); }

// -- axes

const ROLES = [['roll', 'Stick left and right', 'Roll', 'Move your stick fully left and right'], ['pitch', 'Stick forward and back', 'Pitch', 'Push your stick forward and pull it back'],
  ['rudder', 'Rudder', 'Pedals or stick twist', 'Push your pedals, or twist your stick'], ['throttle', 'Throttle', 'The left lever, or your only one', 'Move your throttle fully forward and back'],
  ['throttle_right', 'Second throttle', 'Only if your throttle splits in two', 'Move only the right throttle lever'], ['collective', 'Collective', 'The helicopter lever', 'Move your collective fully up and down'],
  ['brake_left', 'Left toe brake', 'Only if you have one', 'Press the left toe brake'], ['brake_right', 'Right toe brake', 'Only if you have one', 'Press the right toe brake']];
const wanted = () => ROLES.filter(([r]) => S.profile.levers === 'none' ? !/throttle|collective/.test(r) : S.profile.levers === 'throttle' ? r !== 'collective' : S.profile.levers === 'collective' ? !r.startsWith('throttle') : true);
function listen(role) {
  const [, name, , ask] = ROLES.find(r => r[0] === role);
  let base = null;
  const live = h('div', {}), msg = h('div.press', {}, ask), manual = h('select', {'aria-label': 'Pick the axis yourself', onchange: e => use(...e.target.value.split('|'))}, h('option', {}, 'Or pick it from this list'));
  const use = run(async (device, key) => {
    stopPoll();
    const old = Object.entries(S.profile.axes).find(([r, a]) => r !== role && a && a.device === device && a.key === key);
    if (old && !confirm(`This lever is already your ${ROLES.find(r => r[0] === old[0])[1].toLowerCase()}. Use it here instead?`)) return closeDlg();
    const axes = {...S.profile.axes, [role]: {device, key, filter: S.profile.axes[role]?.filter || {}}};
    if (old) axes[old[0]] = null;
    await save({axes}); closeDlg(); toast(`${name}: ${label(device)}, ${keyName(key)}`); render(true);
  });
  dialog(h('h2', {style: 'margin:0'}, name), msg, live, h('div.row', {}, manual, h('span.grow'), h('button', {onclick: closeDlg}, 'Cancel')));
  startPoll(j => {
    const all = Object.entries(j.devices).flatMap(([d, v]) => Object.entries(v.axes).map(([k, x]) => [d, k, x]));
    if (!base) {
      base = new Map(all.map(([d, k, x]) => [d + k, x])); manual.append(...all.map(([d, k]) => h('option', {value: d + '|' + k}, `${label(d)}: ${keyName(k)}`)));
      if (!all.length) msg.textContent = 'No joystick found. Plug it in and try again.';
      return;
    }
    for (const [d, k, x] of all) if (!base.has(d + k)) base.set(d + k, x);
    const best = all.map(a => [Math.abs(a[2] - base.get(a[0] + a[1])), ...a]).sort((a, b) => b[0] - a[0])[0];
    if (best && best[0] > .35) use(best[1], best[2]);
    else if (best) live.replaceChildren(h('p.small.soft', {}, `Listening. Most movement: ${label(best[1])}, ${keyName(best[2])}`), h('div.bar', {style: 'width:100%'}, h('div', {style: `width:${Math.min(100, best[0] * 280)}%`})));
  });
}
function axesTable() {
  const p = S.profile, edit = (role, f) => run(async e => { const axes = structuredClone(p.axes); Object.assign(axes[role].filter ||= {}, f(e.target)); await save({axes}); render(true); });
  const pct = (role, k, max) => h('select', {'aria-label': k, onchange: edit(role, t => ({[k]: k === 'curvature' ? [t.value / 100] : t.value / 100}))},
    [...new Set([0, 2, 5, 10, 15, 20, 25, 30, 40].filter(x => x <= max))].map(x => h('option', {value: x, selected: Math.round(100 * ([p.axes[role].filter?.[k]].flat()[0] || 0)) === x}, x)));
  return h('div.card', {style: 'overflow-x:auto'}, h('table', {}, h('tr', {}, ['Control', 'Your lever', 'Reversed', 'Curve', 'Dead zone', ''].map(t => h('th', {}, t))),
    wanted().map(([role, name, hint]) => { const a = p.axes[role];
      return h('tr', {}, h('td', {}, h('b', {}, name), h('div.small.soft', {}, hint)), h('td', {}, a ? [label(a.device), h('div.small.soft', {}, keyName(a.key))] : h('span.soft', {}, 'Not set')),
        h('td', {}, a && h('input', {type: 'checkbox', 'aria-label': 'Reversed', checked: !!a.filter?.invert, onchange: edit(role, t => ({invert: t.checked}))})),
        h('td', {}, a && pct(role, 'curvature', 40)), h('td', {}, a && pct(role, 'deadzone', 10)),
        h('td', {}, h('div.row', {}, h('button', {onclick: () => listen(role)}, a ? 'Change' : 'Set'), a && h('button.quiet', {onclick: run(async () => { await save({axes: {...p.axes, [role]: null}}); render(true); })}, 'Clear')))); })));
}

// -- lever question

const LEVERS = [['both', 'Both', 'A throttle and a collective.'], ['collective', 'Only a collective', 'We can use it as throttle in planes.'], ['throttle', 'Only a throttle', 'We can use it as collective in helicopters.'], ['none', 'Neither yet', 'You can change this later.']];
function leverQuestion(after) {
  return h('div.choices', {}, LEVERS.map(([k, n, t]) => h('button.choice' + (S.profile.levers === k ? '.on' : ''), {'aria-pressed': S.profile.levers === k, onclick: run(async () => {
    const m = structuredClone(S.profile.modules);
    if (S.profile.levers !== k) for (const x of Object.values(m)) if (k === 'none' || (k !== 'both' && x.use !== k)) delete x.use;
    await save({levers: k, modules: m}); mods = null; loads++; after ? after() : render(true);
  })}, h('b', {}, n), t)));
}

// -- controls

let loads = 0;
let skipped = [];
async function loadMods() { const me = ++loads, r = await api('modules'); if (me === loads) { mods = r.modules; skipped = r.skipped; } }
const useWords = k => k === 'helicopter' ? {collective: 'Collective', throttle: 'Throttle', both: 'Both'} : {throttle: 'Throttle', collective: 'Collective', both: 'Both'};
const useHelp = (k, u) => k === 'helicopter' ? {collective: 'Collective lifts. Engine throttle stays in the cockpit.', throttle: 'Your throttle lifts the helicopter.', both: 'Collective lifts, throttle runs the engine if it has an axis for it.'}[u]
  : {throttle: 'Normal throttle.', collective: 'Your collective is the throttle.', both: 'Throttle is the throttle. Collective turns nozzles, if there are any.'}[u];
function controls() {
  const p = S.profile, ready = Object.values(p.axes).some(Boolean);
  const out = [h('h1', {}, 'Controls'), h('p', {}, 'Tell us once which lever does what. We then set it in every aircraft, and in each new one you buy.'), h('h2', {}, '1. Your axes'), axesTable(), h('div', {id: 'missing'})];
  if (['throttle', 'both'].includes(p.levers)) out.push(h('label.card.row', {}, h('input', {type: 'checkbox', checked: p.flip_throttle_heli, onchange: run(async e => save({flip_throttle_heli: e.target.checked}))}), h('span.grow', {}, h('b', {}, 'In helicopters, reverse my throttle when it is the collective'), h('div.small.soft', {}, 'Pull back to go up, like a real collective.'))));
  out.push(h('p.small.soft', {}, 'After the first time, check in DCS that the levers move the right way. If one is backwards, tick Reversed here and apply again.'), h('h2', {}, '2. Your aircraft'));
  if (!mods) { loadMods().then(() => tab === 'controls' && render(true), e => toast(e.message, true)); return [...out, h('p', {}, 'Looking for aircraft…')]; }
  if (!mods.length) return [...out, h('div.card.tip', {}, S.install ? 'No aircraft found.' : 'DCS was not found on this PC. Pick its folder under Setup.')];
  const good = mods.filter(m => !m.error);
  out.push(h('div.row', {style: 'margin-bottom:12px'}, h('button.main', {disabled: !ready, onclick: run(() => applyTo(good.map(m => m.name)))}, 'Set my axes in all aircraft'), !ready && h('span.soft', {}, 'Set your axes first.')));
  out.push(mods.map(m => h('div.card', {}, h('div.row', {}, h('div.grow', {}, h('h3', {}, m.title, ' ', m.new && h('span.tag', {}, 'New')), h('span.small.soft', {}, m.kind === 'helicopter' ? 'Helicopter' : 'Plane', m.applied ? `. Set on ${m.applied}` : '. Not set yet')),
    m.error ? null : [p.levers !== 'none' && m.has_axes && seg(Object.entries(useWords(m.kind)).filter(([k]) => p.levers === 'both' || k === p.levers), m.use, async v => {
      const all = structuredClone(p.modules); (all[m.name] ||= {}).use = v; await save({modules: all}); m.use = v; render(true); }),
      h('button', {onclick: run(() => buttons(m.name))}, 'Button advice'), m.has_axes && h('button', {disabled: !ready, onclick: run(() => applyTo([m.name]))}, 'Set axes')]),
    m.error ? h('p.i3', {style: 'margin:8px 0 0'}, m.error) : p.levers !== 'none' && m.has_axes && h('div.small.soft', {style: 'margin-top:6px'}, useHelp(m.kind, m.use)))));
  if (skipped.length) out.push(h('p.small.soft', {}, `Left alone, because the only mod we support is the A-4E-C: ${skipped.join(', ')}.`));
  api('devices').then(j => {
    const box = $('#missing'); if (!box) return;
    if (j.error) return box.append(h('div.card.tip', {}, 'Joysticks could not be read: ' + j.error));
    const gone = Object.entries(j.missing), fix = gone.filter(([, d]) => d);
    if (gone.length) box.append(h('div.card.tip.row', {}, h('span.grow', {}, fix.length ? 'These joysticks have a new ID on this PC. That happens after moving to another computer.' : `Not connected: ${[...new Set(gone.map(([r]) => label(p.axes[r].device)))].join(', ')}.`),
      fix.length > 0 && h('button', {onclick: run(async () => { const axes = structuredClone(p.axes); for (const [r, d] of fix) axes[r].device = d; await save({axes}); render(true); })}, 'Link them again')));
  }).catch(() => {});
  return out;
}
async function applyTo(names) {
  if (names.length > 3) toast('Reading your aircraft. This can take a moment.');
  const {report} = await api('preview', {modules: names}), n = report.filter(r => r.devices.length).length;
  dialog(h('h2', {style: 'margin:0 0 8px'}, n ? `This changes ${n} aircraft` : 'Everything is already set'),
    report.map(r => (r.devices.length || r.notes.length || r.error) && h('details', {open: names.length === 1}, h('summary', {}, h('b', {}, r.title), r.error ? ' cannot be set' : r.devices.length ? '' : ' (no change)'), r.error && h('p.i3', {}, r.error),
      r.devices.map(d => h('div', {}, h('b.small', {}, d.device), h('ul', {}, d.changes.map(c => h('li', {}, `${c.axis}: ${words_(c.before)} → ${words_(c.after)}`))))), r.notes.map(t => h('p.small.soft', {}, t)))),
    h('p.small.soft.gap', {}, 'A backup is made first. Your buttons and other settings stay as they are.'),
    h('div.row', {}, h('span.grow'), h('button', {onclick: closeDlg}, n ? 'Cancel' : 'Close'), h('button.main', {onclick: run(async () => {
      const r = await api('apply', {modules: names}); await loadMods(); S.profile = (await api('state')).profile; closeDlg(); toast(r.files ? 'Done. Check it once in DCS.' : 'Marked as done.'); render(true); })}, n ? 'Set axes' : 'Mark as done')));
}

// -- buttons

let mod = null, search = '';
async function buttons(name, keep) { mod = {name, ...await api(`module?name=${encodeURIComponent(name)}&search=${encodeURIComponent(search)}`)}; tab = 'buttons'; render(keep); }
function cmdRow(c) {
  const b = mod.bound[c.hash] || [];
  return h('li', {}, h('span.grow', {}, c.name, c.category && h('span.small.soft', {}, ' · ' + c.category)), b.map(x => h('span.tag', {}, `${x.label}: ${keyName(x.show)} `, h('button.term.quiet', {'aria-label': `Remove ${keyName(x.key)} from ${c.name}`, onclick: run(async () => { await api('button', {module: mod.name, device: x.device, hash: c.hash, key: x.key, remove: true}); await buttons(mod.name, true); })}, '×'))),
    h('button', {onclick: () => press(c)}, b.length ? 'Add' : 'Set'));
}
function press(c) {
  let base = null;
  const box = h('div.press', {}, 'Press the button on your joystick'), dev = h('select', {'aria-label': 'Joystick'}), num = h('input', {type: 'text', size: 4, placeholder: 'No.', 'aria-label': 'Button number'});
  const set = async (device, key, replace) => {
    stopPoll();
    const r = await api('button', {module: mod.name, device, hash: c.hash, key, replace});
    if (r.taken) return box.replaceChildren(h('p', {}, `${keyName(key)} already does: ${r.taken.join(', ')}`), h('div.row', {style: 'justify-content:center'}, h('button.main', {onclick: run(() => set(device, key, true))}, 'Use it here instead'), h('button', {onclick: closeDlg}, 'Keep it as it is')));
    closeDlg(); toast(`${c.name}: ${keyName(key)}`); await buttons(mod.name, true);
  };
  dialog(h('h2', {style: 'margin:0'}, c.name), box, h('details', {}, h('summary', {}, 'Or type the button number'), h('div.row', {}, dev, num, h('button', {onclick: run(() => { if (!/^\d+$/.test(num.value)) throw Error('Type a number.'); return set(dev.value, 'JOY_BTN' + (+num.value)); })}, 'Set'))), h('div.row', {}, h('span.grow'), h('button', {onclick: closeDlg}, 'Cancel')));
  startPoll(j => {
    if (!base) { base = Object.fromEntries(Object.entries(j.devices).map(([d, v]) => [d, new Set(v.buttons)])); dev.append(...Object.keys(j.devices).map(d => h('option', {value: d}, label(d)))); return; }
    for (const [d, v] of Object.entries(j.devices)) { const k = v.buttons.find(b => !base[d]?.has(b)); if (k) { set(d, k).catch(e => toast(e.message, true)); return; } base[d] = new Set(v.buttons); }
  }, 60);
}
function buttonsPage() {
  return [h('p', {}, h('a', {href: '#', onclick: e => { e.preventDefault(); go('controls'); }}, '← All aircraft')), h('h1', {}, mod.title), h('p', {}, mod.intro),
    mod.rows.map(r => h('details.card', {}, h('summary', {}, h('b', {}, r.title), ' ', h('span.' + 'p' + r.priority, {}, ['', 'Must have', 'Good to have', 'Nice extra'][r.priority]), r.commands.some(c => mod.bound[c.hash]) && h('span.i1', {}, ' ✓ set'),
      h('div', {style: 'padding-left:18px'}, h('span.soft', {}, 'Put it here: '), r.where + '. ', r.why)), h('ul.cmds', {}, r.commands.map(cmdRow)))),
    h('h2', {}, 'Any other control'), h('form.row', {onsubmit: run(async e => { e.preventDefault(); search = $('#find').value; await buttons(mod.name, true); })}, h('input', {id: 'find', type: 'search', value: search, placeholder: 'For example: canopy', 'aria-label': 'Search controls'}), h('button', {}, 'Search')),
    mod.found && h('ul.cmds', {}, mod.found.length ? mod.found.map(cmdRow) : h('li', {}, 'Nothing found.'))];
}

// -- other pages

function home() {
  const p = S.profile, n = Object.values(p.axes).filter(Boolean).length;
  const card = (t, s, b, to) => h('div.card.row', {}, h('div.grow', {}, h('h3', {}, t), h('span', {}, s)), h('button', {onclick: () => go(to)}, b));
  return [h('div.hello', {}, h('img', {src: 'logo.png', alt: 'Group logo'}), h('h1', {}, 'Ready when you are')), !S.install && h('div.card.tip.row', {}, h('span.grow', {}, 'DCS was not found on this PC. You can look around, but aircraft need a DCS folder.'), h('button', {onclick: () => go('setup')}, 'Pick the folder')),
    card('Graphics', !S.values ? S.options_error : S.doctor.length ? `${S.doctor.length} thing${S.doctor.length > 1 ? 's' : ''} worth fixing.` : 'No obvious problems.', 'Open graphics', 'graphics'),
    card('Controls', n ? `${n} axes set.` : 'Your axes are not set yet.', 'Open controls', 'controls'), card('Words', 'DLSS, MSAA, TDC and the rest, in plain words with pictures.', 'Look them up', 'words'),
    h('h2', {}, 'Good habits'), h('ul', {}, ['Close DCS before you save. It overwrites these files when it exits.', 'Change one thing, fly the same mission, then change the next.', 'Press Right Ctrl + Pause in DCS to see your frame rate.', 'Update DCS, then test before you change settings. An update can slow things down by itself.', 'After a big update, the first flight can stutter while DCS rebuilds its shaders. Fly a few minutes before you judge.'].map(t => h('li', {}, t)))];
}
function words() {
  const list = h('div'), fill = q => list.replaceChildren(...S.glossary.filter(g => (g.term + g.long + g.text).toLowerCase().includes(q.toLowerCase())).map(g => h('div.card', {}, h('h3', {}, g.term), h('div.soft', {}, g.long), h('p', {style: 'margin:6px 0 0'}, g.text), g.img && h('button', {style: 'margin-top:10px', onclick: () => term(g.term)}, 'Show the difference'))));
  fill(''); return [h('h1', {}, 'Words'), h('p', {}, h('input', {type: 'search', placeholder: 'Search, for example DLSS', 'aria-label': 'Search words', oninput: e => fill(e.target.value)})), list];
}
function backups() {
  const list = h('div', {}, 'Loading…');
  api('backups').then(({backups: b}) => list.replaceChildren(...(b.length ? b.map(x => h('div.card.row', {}, h('div.grow', {}, h('h3', {}, x.why), h('span.small.soft', {}, `${x.time}, ${x.files.length} file${x.files.length > 1 ? 's' : ''}`)),
    h('button', {onclick: run(async () => { if (!confirm(`Put back how it was before "${x.why}"? A backup of now is made first.`)) return; S = await api('restore', {id: x.id}); dirty = {}; mods = null; toast('Put back.'); render(); })}, 'Go back to before this'))) : [h('p', {}, 'No backups yet. One is made before every change.')])), e => toast(e.message, true));
  return [h('h1', {}, 'Backups'), h('p', {}, 'Every save makes a copy first, so you can always go back.'), list];
}
function setup() {
  const p = S.profile, folder = (k, title, cur, all, hint) => { const i = h('input', {type: 'text', value: cur, style: 'width:100%', 'aria-label': title, list: 0}); return h('div.card', {}, h('h3', {}, title), h('p.small.soft', {}, hint), h('div.row', {}, h('div.grow', {}, i), h('button', {onclick: run(async () => { S = await api('setup', {[k]: i.value.trim().replace(/^"|"$/g, '')}); mods = null; toast('Folder saved.'); render(true); })}, 'Use this')), all.length > 1 && h('p.small', {}, 'Also found: ' + all.filter(x => x !== cur).join(', '))); };
  return [h('h1', {}, 'Setup'), h('h2', {}, 'Which levers do you have?'), leverQuestion(), h('h2', {}, 'What do you look at?'), displayPicker(), h('h2', {}, 'New aircraft'),
    h('label.card.row', {}, h('input', {type: 'checkbox', checked: p.auto_new, onchange: run(e => save({auto_new: e.target.checked}))}), h('span.grow', {}, h('b', {}, 'Set up new aircraft by itself'), h('div.small.soft', {}, 'Runs when this tool starts. If you have both levers, it asks which one to use. It never touches aircraft you set up yourself.'))),
    h('h2', {}, 'Folders'), folder('install', 'DCS World', S.install, S.installs, 'The folder with Mods and Scripts in it.'), folder('saved', 'Your DCS settings', S.saved, S.saves, 'Usually Saved Games\\DCS.'),
    h('h2', {}, 'Updates'), updates(),
    h('h2', {}, 'Move to another PC'), h('p', {}, 'Your choices are in one file: ', h('code', {}, S.home + '\\profile.json'), '. Copy it to the same place on the other PC. If joysticks get a new ID there, Controls offers to link them again.'),
    h('button', {onclick: () => { wizard = 1; render(); }}, 'Run the first questions again')];
}
function first() {
  const step = (n, title, text, body, back) => [h('p.soft', {}, `Step ${n} of 3`), h('h1', {}, title), h('p', {}, text), body, h('div.row.gap', {}, back && h('button', {onclick: () => { wizard--; render(); }}, 'Back'))];
  const p = S.profile, next = () => { wizard++; render(); };
  if (wizard === 1) return step(1, 'Do you have a collective, a throttle, or both?', 'A throttle sets engine power in planes. A collective is the lever beside a helicopter seat. You can change this later under Setup.', leverQuestion(next));
  if (wizard === 2) return step(2, 'Which lever does what?', 'Press Set and move the lever. This becomes your default for every aircraft. Skip what you do not have.', h('div', {}, axesTable(), h('button.main', {onclick: next}, 'Next')), true);
  return step(3, 'What do you look at?', 'Your resolution and refresh rate, or your headset, decide how hard your PC has to work.', h('div', {}, displayPicker(), h('h2', {}, 'What matters most?'),
    h('div.choices', {}, Object.entries(goalWords).map(([k, [n, t]]) => h('button.choice' + (p.goal === k ? '.on' : ''), {'aria-pressed': p.goal === k, onclick: run(async () => { await saveView({goal: k}); render(true); })}, h('b', {}, n), t))),
    h('button.main', {onclick: run(async () => { await save({first_run_done: true}); wizard = 0; mods = null; S = await api('state'); go('home'); if (S.install) { await loadMods(); banner(); } })}, 'Done')), true);
}

async function restart() {
  if (Object.keys(dirty).length && !confirm('Your graphics changes are not saved. Restart anyway?')) return;
  await api('restart', {}); document.body.replaceChildren(h('main', {}, h('h1', {}, 'Restarting'), h('p', {}, 'The new version opens in a new tab. You can close this one.')));
}
function updates() {
  const u = S.update, words = {idle: '', checking: 'Looking for a new version…', downloading: `Downloading version ${u.new}…`, current: 'You have the newest version.', ready: `Version ${u.new} is in place. Restart the tool to use it.`, failed: `Could not update: ${u.error}. This version keeps working.`};
  if (!u.can) return h('div.card', {}, 'You run the tool from its code or as a demo, so it does not update itself. The exe does.');
  return h('div.card', {}, h('label.row', {}, h('input', {type: 'checkbox', checked: S.profile.auto_update, onchange: run(e => save({auto_update: e.target.checked}))}), h('span.grow', {}, h('b', {}, 'Update by itself'), h('div.small.soft', {}, 'Looks on GitHub each time the tool starts. Nothing about you or your PC is sent along.'))),
    h('div.row.gap', {}, h('span.grow', {}, `Version ${S.version}. ${words[u.state]}`), u.state === 'ready' ? h('button.main', {onclick: run(restart)}, 'Restart now') : h('button', {onclick: run(async () => { S.update = await api('check', {}); render(true); })}, 'Check now')));
}
const TABS = [['home', 'Start', home], ['graphics', 'Graphics', graphics], ['controls', 'Controls', controls], ['words', 'Words', words], ['backups', 'Backups', backups], ['setup', 'Setup', setup]];
function go(t) { tab = t; render(); }
function banner() {
  const p = S.profile, b = $('#banner'), fresh = (mods || []).filter(m => m.new && !m.error && m.has_axes);
  b.replaceChildren(...[S.demo && h('div', {}, 'Demo: pretend aircraft and joysticks. Nothing real is changed.'), S.running && h('div', {}, 'DCS is running. Close it before you save. ', h('button', {onclick: run(async () => { S = await api('state'); render(true); })}, 'Check again')), S.note && h('div', {}, S.note),
    S.update.state === 'ready' && h('div', {}, `Version ${S.update.new} is in place. It starts next time, or `, h('button', {onclick: run(restart)}, 'Restart now')),
    !wizard && p.auto_new && p.levers === 'both' && fresh.length > 0 && Object.values(p.axes).some(Boolean) && h('div', {}, `New aircraft: ${fresh.map(m => m.title).join(', ')}. Choose collective, throttle or both. `, h('button', {onclick: () => go('controls')}, 'Choose'), ' ', h('button', {onclick: run(async () => { await api('seen', {modules: fresh.map(m => m.name)}); fresh.forEach(m => m.new = false); render(true); })}, 'Not now'))].filter(Boolean));
}
function render(stay) {
  const y = scrollY, focus = document.activeElement?.id;
  $('#nav').replaceChildren(...(wizard ? [] : TABS.map(([k, n]) => h('a' + (k === tab || (tab === 'buttons' && k === 'controls') ? '.on' : ''), {href: '#', 'aria-current': k === tab ? 'page' : null, onclick: e => { e.preventDefault(); go(k); }}, n))));
  const open = stay ? [...document.querySelectorAll('main details')].map(d => d.open) : [];
  $('#main').replaceChildren(...[(wizard ? first : tab === 'buttons' ? buttonsPage : TABS.find(t => t[0] === tab)[2])()].flat(9).filter(Boolean));
  if (stay) { document.querySelectorAll('main details').forEach((d, i) => { if (open[i]) d.open = true; }); if (focus) document.getElementById(focus)?.focus({preventScroll: true}); }
  banner(); scrollTo(0, stay ? y : 0);
}
$('#quit').addEventListener('click', run(async () => { if (Object.keys(dirty).length && !confirm('Your graphics changes are not saved. Quit anyway?')) return; await api('quit', {}); document.body.replaceChildren(h('main', {}, h('h1', {}, 'Closed'), h('p', {}, 'You can close this page.'))); }));
setInterval(() => api('backups').catch(() => {}), 60000);       // tells the tool this page is still open
(async () => {
  setTimeout(async function look() { try { const u = await api('update'); if (S && u.state !== S.update.state) { S.update = u; if (u.state === 'ready') banner(); } if (/idle|checking|downloading/.test(u.state) && u.can && S.profile.auto_update) setTimeout(look, 3000); } catch { /* the page says so elsewhere */ } }, 3000);
  try { S = await api('state'); wizard = S.profile.first_run_done ? 0 : 1; render(); if (S.install && !wizard) { await loadMods(); banner(); } }
  catch (e) { $('#main').replaceChildren(h('h1', {}, 'Could not start'), h('p', {}, e.message)); }
})();
