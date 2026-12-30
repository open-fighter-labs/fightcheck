// The browser worker receives only files the user selected. Never evaluate their contents.
'use strict';
const MiB = 1024 * 1024;
const base = (path) => path.split('/').at(-1);
const lower = (s) => s.toLowerCase();
const digest = async (data) =>
  Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256', data)), (b) =>
    b.toString(16).padStart(2, '0'),
  ).join('');

function groups(entries) {
  if (!entries.length) throw Error('Choose an extracted fighter folder or an SFF file.');
  if (entries.length > 10000) throw Error('Select fewer than 10,001 files per scan.');
  const paths = new Map();
  let size = 0;
  for (const [path, file] of entries) {
    if (path.split('/').some((p) => !p || p === '.' || p === '..' || /[\\:\0]/.test(p)))
      throw Error('Invalid folder path.');
    if (paths.has(path)) throw Error('Duplicate path. Choose one folder at a time.');
    if (file.size > 256 * MiB || (size += file.size) > 1024 * MiB)
      throw Error('Select a smaller roster. Maximum 256 MiB per file and 1 GiB total.');
    paths.set(path, file);
  }
  if (![...paths.keys()].some((k) => /\.(def|sff)$/i.test(k)))
    throw Error('No DEF or SFF found. Extract any ZIP first, then choose the fighter folder.');
  // A folder picker includes the selected root in every relative path.
  const roots = new Set([...paths.keys()].map((path) => path.split('/')[0]));
  const loose = [...paths.keys()].every((path) => !path.includes('/'));
  const single = roots.size === 1 && !loose;
  const result = new Map();
  const ownDef = [...paths.keys()].some((path) => path.split('/').length === 2 && /\.def$/i.test(path));
  const stem =
    [...paths.keys()].find((path) => /\.def$/i.test(path)) ||
    [...paths.keys()].find((path) => /\.sff$/i.test(path));
  const ownSff = ![...paths.keys()].some((path) => /\.def$/i.test(path)) && stem.split('/').length === 2;
  for (const [path, file] of paths) {
    const parts = path.split('/');
    if (single && !ownDef && !ownSff) parts.shift();
    if (!loose && parts.length < 2) continue;
    const folder = loose ? base(stem).slice(0, -4) : parts.shift();
    if (!result.has(folder)) result.set(folder, new Map());
    result.get(folder).set(parts.join('/'), file);
  }
  if (!result.size || result.size > 100) throw Error('Choose a fighter or a roster of up to 100 folders.');
  return [...result].sort(([a], [b]) => (a < b ? -1 : a > b ? 1 : 0));
}

async function lines(file) {
  if (file.size > 32 * MiB) throw Error(file.name + ' exceeds the 32 MiB text limit');
  const raw = await file.arrayBuffer();
  let text;
  try {
    text = new TextDecoder('utf-8', { fatal: true }).decode(raw);
  } catch {
    text = new TextDecoder('windows-1252').decode(raw);
  }
  const out = [];
  for (const [i, rawLine] of text.split(/\r\n|[\n\r\v\f\x1c-\x1e\x85\u2028\u2029]/).entries()) {
    const line = rawLine.split(';', 1)[0].trim();
    if (line) out.push([i + 1, line]);
  }
  return out;
}

async function definition(folder, files) {
  const defs = [...files.keys()].filter((p) => !p.includes('/') && /\.def$/i.test(p)).sort();
  const primary = defs.filter((p) => lower(p.slice(0, -4)) === lower(folder));
  if (primary.length === 1) return primary[0];
  const choices = [];
  for (const p of defs)
    if ((await lines(files.get(p))).some(([, s]) => lower(s) === '[files]')) choices.push(p);
  if (choices.length !== 1) throw Error('Expected folder.def or one unambiguous fighter DEF with [Files]');
  return choices[0];
}

async function references(item, files, mandatory) {
  const { errors, warnings, folder } = item;
  const def = (item.definition = await definition(folder, files));
  let section = '';
  const entries = new Map(),
    resolved = new Map();
  for (const [n, line] of await lines(files.get(def))) {
    if (line.startsWith('[')) {
      section = lower(line.replace(/^\[+|\]+$/g, ''));
      continue;
    }
    const eq = line.indexOf('=');
    if (eq < 0) continue;
    const key = lower(line.slice(0, eq).trim()),
      value = line
        .slice(eq + 1)
        .trim()
        .replace(/^"+|"+$/g, '');
    if (!value) continue;
    if (section === 'info') {
      if (['name', 'displayname', 'author'].includes(key)) item[key] = value;
      if (key === 'localcoord' && !/^\d+\s*,\s*\d+$/.test(value))
        errors.push(`${def}:${n} expected localcoord = width,height`);
    }
    if (section === 'files' && /^(cmd|cns|st\d*|stcommon|sprite|anim|sound|pal\d+)$/.test(key)) {
      if (entries.has(key)) warnings.push(`${def}:${n} repeated ${key}, using last entry`);
      entries.set(key, [n, value]);
    }
  }
  if (!item.name) errors.push(def + ': missing [Info] name');
  for (const key of mandatory) if (!entries.has(key)) errors.push(def + ': missing [Files] ' + key);
  const folded = new Map();
  for (const p of files.keys()) {
    const name = lower(p);
    folded.set(name, folded.has(name) ? null : p);
  }
  for (const [key, [n, raw]] of entries) {
    const path = raw.replaceAll('\\', '/');
    const parts = path.split('/').filter((p) => p && p !== '.');
    const where = `${def}:${n} ${key}`;
    if (path.startsWith('/') || parts.includes('..') || raw.includes(':')) {
      errors.push(where + ' points outside the package or uses a drive path');
      continue;
    }
    let ref = parts.join('/') || '.';
    if (!files.has(ref)) {
      const match = folded.get(lower(ref));
      if (match) {
        ref = match;
        warnings.push(where + ' match filename case to ' + ref);
      } else if (key === 'stcommon' && lower(ref) === 'common1.cns') {
        item.engineProvided = ref;
        continue;
      } else {
        errors.push(where + ' missing or ambiguous file ' + ref);
        continue;
      }
    }
    if (!files.get(ref).size) {
      errors.push(where + ' empty file ' + ref);
      continue;
    }
    resolved.set(key, ref);
  }
  return resolved;
}

async function portability(file, warnings) {
  let victory = 0;
  const check = () => {
    if (victory) warnings.push(`${file.name}:${victory} state 180 has no controllers. Review for MUGEN 1.1`);
  };
  for (const [n, line] of await lines(file)) {
    if (/^\[\s*statedef\b/i.test(line)) {
      check();
      victory = /^\[\s*statedef\s+180\s*\]$/i.test(line) ? n : 0;
    } else if (/^\[\s*state\b/i.test(line)) victory = 0;
    if (/\bP2Dist\s+X\s*=\s*\[[^\]]+\]\s*&&/i.test(line))
      warnings.push(`${file.name}:${n} test P2Dist range in MUGEN 1.1. Consider explicit bounds`);
  }
  check();
}

function directory(raw, name, visual) {
  const v = new DataView(raw),
    size = v.byteLength;
  const u = (i) => v.getUint16(i, true),
    s = (i) => v.getInt16(i, true),
    d = (i) => v.getUint32(i, true);
  if (size < 68 || new TextDecoder().decode(new Uint8Array(raw, 0, 12)) !== 'ElecbyteSpr\0')
    throw Error(name + ': invalid SFF header');
  const version = v.getUint8(15),
    ids = new Set();
  let count;
  if (version === 1) {
    count = d(20);
    let offset = d(24);
    if (!count || count > 500000 || offset < 512 || d(28) !== 32 || offset + 32 * count > size)
      throw Error('Invalid or oversized SFF v1 directory');
    const rows = [];
    for (let i = 0; i < count; i++) {
      const next = d(offset),
        len = d(offset + 4),
        start = offset + 32,
        end = start + len,
        link = u(offset + 16);
      const label = 'SFF v1 sprite ' + i;
      if (end > size || (len && len < 128)) throw Error(label + ' has invalid data length');
      if (!len && link >= i) throw Error(label + ' has invalid back reference ' + link);
      if (next && (next < end || next > size)) throw Error(label + ' has invalid next offset');
      if (i + 1 < count && (!next || next + 32 > size))
        throw Error('SFF v1 directory ends early at sprite ' + i);
      const g = u(offset + 12),
        num = u(offset + 14);
      ids.add(g + ',' + num);
      rows.push([g, num, s(offset + 8), s(offset + 10), start, len, link, v.getUint8(offset + 18)]);
      offset = next;
    }
    visual.legacy = rows;
  } else if (version === 2) {
    const offset = d(36);
    count = d(40);
    if (!count || count > 500000 || offset < 68 || offset + 28 * count > size)
      throw Error(name + ': invalid or oversized SFF v2 directory');
    for (let i = offset; i < offset + 28 * count; i += 28) ids.add(u(i) + ',' + u(i + 2));
  } else throw Error(name + ': unknown SFF version');
  visual.sff = new Uint8Array(raw);
  return { version, ids, duplicate: count > ids.size };
}

async function sprites(item, files, refs, rules, budget) {
  const file = files.get(refs.get('sprite'));
  if (!file) return;
  if ((budget.remaining -= file.size) < 0)
    throw Error('Inspector exceeds 192 MiB of SFF data. Inspect a smaller selection.');
  const { visual, warnings } = item;
  const { ids, duplicate, version } = directory(await file.arrayBuffer(), file.name, visual);
  const absent = (keys) => keys.filter((k) => !ids.has(k));
  const missing = absent(rules.required),
    missingThrow = absent(rules.throwKeys),
    missingPortraits = absent(['9000,0', '9000,1']);
  item.sprites = {
    version,
    total: ids.size,
    required: rules.required.length - missing.length,
    throw: rules.throwKeys.length - missingThrow.length,
    missing,
    missingThrow,
    missingPortraits,
  };
  if (duplicate) warnings.push('Duplicate sprite keys in SFF. Review sprite order');
  if (missing.length)
    warnings.push(`Missing ${missing.length}/63 reaction sprites. Check throw poses and axes`);
  if (missingPortraits.length) warnings.push('Check select and versus portraits 9000,0 and 9000,1');
  for (const [key, p] of refs) {
    if (!key.startsWith('pal') || Object.keys(visual.palettes).length >= 32) continue;
    const pal = files.get(p);
    if (![768, 772].includes(pal.size)) {
      (visual.notes ??= []).push(pal.name + ' is not a 256-color ACT palette.');
      continue;
    }
    visual.palettes[key] = { name: pal.name, data: new Uint8Array(await pal.slice(0, 768).arrayBuffer()) };
  }
  return ids;
}

async function animation(item, path, file, ids) {
  item.animationFile = path;
  const actions = new Set(),
    keys = new Set(),
    absent = new Set(),
    gaps = [];
  const frames = (item.visual.frames = []);
  let action = null;
  for (const [line, text] of await lines(file)) {
    const heading = text.match(/^\[\s*begin\s+action\s+(-?\d+)\s*\]$/i);
    if (heading) {
      action = Number(heading[1]);
      if (actions.has(action)) item.warnings.push(`${file.name}:${line} duplicate action ${action}`);
      actions.add(action);
      continue;
    }
    const match = text.match(/^(\d+)\s*,\s*(\d+)\s*,/);
    if (!match || action === null) continue;
    if (frames.length >= 250000) throw Error('AIR exceeds the 250,000 frame review limit');
    const sprite = Number(match[1]) + ',' + Number(match[2]);
    frames.push([action, line, sprite]);
    keys.add(sprite);
    if (ids && !ids.has(sprite)) {
      absent.add(sprite);
      gaps.push({ sprite, action, line });
    }
  }
  item.actions = actions.size;
  item.referencedSprites = keys.size;
  if (!actions.has(0)) item.errors.push(file.name + ': missing standing action 0');
  if (!ids) return;
  item.missingFrames = gaps;
  item.missingReferences = [...absent].sort((a, b) => {
    const [g, n] = a.split(',').map(Number),
      [h, m] = b.split(',').map(Number);
    return g - h || n - m;
  });
  if (gaps.length)
    item.errors.push(
      `${file.name}:${gaps[0].line} missing sprite ${gaps[0].sprite} (${absent.size} unresolved, ${gaps.length} frame lines)`,
    );
}

function advice(item, messages) {
  const steps = [],
    s = item.sprites;
  if (!s) steps.push(messages.archive);
  if (item.errors.some((e) => e.includes('pal') && e.includes('missing'))) steps.push(messages.palette);
  if (item.warnings.some((e) => e.includes('filename case'))) steps.push(messages.case);
  if (item.missingFrames?.length) steps.push(messages.frames);
  if (s?.missingThrow.length) steps.push(messages.throws);
  else if (s?.missing.length) steps.push(messages.reactions);
  if (s?.missingPortraits.length) steps.push(messages.portraits);
  return steps.length ? steps : [messages.default];
}

async function scan(entries, rules, progress) {
  if (!globalThis.crypto?.subtle)
    throw Error(
      'Open the scanner over HTTPS, on localhost or as a downloaded HTML file to enable file checks.',
    );
  const fighters = [],
    summary = {},
    budget = { remaining: 192 * MiB };
  const folders = groups(entries);
  for (const [folder, files] of folders) {
    progress(`Scanning ${fighters.length + 1} of ${folders.length} · ${folder}`);
    const item = {
      folder,
      errors: [],
      warnings: [],
      runtime: { status: 'untested' },
      validation: {
        firstOpponent: 'Kung Fu Man',
        aiLevel: 8,
        controlledThrow: 'untested',
        smoke: 'untested',
        benchmark: 'untested',
      },
      visual: { palettes: {} },
    };
    const hashes = [];
    for (const path of [...files.keys()].sort())
      hashes.push([path, await digest(await files.get(path).arrayBuffer())]);
    item.files = Object.fromEntries(hashes);
    // Explicit order also handles filenames such as "10" that JS objects would reorder.
    const canonical =
      '{' + hashes.map(([p, h]) => JSON.stringify(p) + ':' + JSON.stringify(h)).join(',') + '}';
    item.buildSha256 = await digest(new TextEncoder().encode(canonical));
    try {
      const loose = files.size === 1 && /\.sff$/i.test(files.keys().next().value);
      const refs = loose
        ? new Map([['sprite', files.keys().next().value]])
        : await references(item, files, rules.mandatory);
      if (loose) item.warnings.push('Sprite archive only. Choose the full folder for DEF and AIR checks.');
      const scripts = new Set([...refs].filter(([k]) => /^(cmd|cns|st)/.test(k)).map(([, v]) => v));
      for (const p of [...scripts].sort()) await portability(files.get(p), item.warnings);
      const ids = await sprites(item, files, refs, rules, budget);
      if (refs.has('anim')) await animation(item, refs.get('anim'), files.get(refs.get('anim')), ids);
    } catch (e) {
      if (e.name !== 'Error' || budget.remaining < 0) throw e;
      item.errors.push(e.message);
    }
    item.status = item.errors.length ? 'fail' : item.warnings.length ? 'warn' : 'pass';
    item.suggestions = advice(item, rules.advice);
    summary[item.status] = (summary[item.status] || 0) + 1;
    fighters.push(item);
  }
  return {
    format: rules.format,
    version: rules.version,
    mode: 'static',
    throwKeys: rules.throwKeys,
    summary,
    fighters,
  };
}

self.onmessage = async ({ data }) => {
  try {
    const report = await scan(data.entries, data.rules, (progress) => self.postMessage({ progress }));
    const buffers = report.fighters.flatMap((f) => (f.visual.sff ? [f.visual.sff.buffer] : []));
    self.postMessage({ report }, buffers);
  } catch (e) {
    self.postMessage({ error: e.message });
  }
};
