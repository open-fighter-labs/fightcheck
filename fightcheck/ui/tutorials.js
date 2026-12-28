// The guide works without local fighters. Only show effect pixels from the matching archive.
const showLesson = (() => {
  const evidence = JSON.parse($('#lessonEvidence').textContent);
  const { tavi, genpaku } = evidence;
  const effects = genpaku.engineTest.actions;
  const strip = $('.frameRows');
  const choices = $('.actionPick');

  function table(target, pair, rows) {
    const header = target.createTHead().insertRow();
    for (const label of ['Check', 'Before', 'After']) header.append(el('th', label));
    const body = target.createTBody();
    for (const [label, value] of rows) {
      const row = body.insertRow();
      const title = el('th', label);
      title.scope = 'row';
      row.append(title);
      for (const side of ['before', 'after']) {
        const state = pair[side];
        const cell = row.insertCell();
        cell.textContent = value(state, side);
        if (label === 'Scan') cell.className = state.status;
      }
    }
  }
  table($('#throwResults'), tavi, [
    ['Scan', (s) => s.status.toUpperCase()],
    ['Own AIR gaps', (s) => s.airGaps],
    ['Sprite entries', (s) => s.entries],
    ['Reactions', (s) => s.reactions + '/63'],
    ['Throw poses', (s) => s.throw + '/11'],
    ['Action 820 warnings', (s) => s.action820Warnings],
    ['HP after throw', (s) => s.hp],
    ['Standing at tick', (s) => s.returnTick],
  ]);
  table($('#effectResults'), genpaku, [
    ['Scan', (s) => s.status.toUpperCase()],
    ['Missing keys', (s) => s.missingKeys.length],
    ['Affected lines', (s) => s.affected.length],
    ['Ticks per effect', (s) => s.ticksPerAction],
    ['SFF keys', (s) => s.entries],
    ['Runs warning on 1300,9', (_, side) =>
      effects.filter((e) => e[side].missingSpriteWarnings).length + '/' + effects.length],
  ]);
  $('#saveEvidence').onclick = () =>
    download(
      new Blob([JSON.stringify(evidence, null, 2)], { type: 'application/json' }),
      'fightcheck-tutorials.json',
    );

  function frame(key, archive, missing) {
    const tile = el('div', '', 'tile');
    const cell = el('div', missing ? 'Missing' : key, 'picture');
    tile.append(cell, el('code', key));
    if (missing) tile.classList.add('absent');
    else if (archive) {
      const canvas = el('canvas');
      canvas.setAttribute('aria-label', 'Sprite ' + key);
      archive
        .paint(canvas, key, 'pal1')
        .then(() => cell.replaceChildren(canvas))
        .catch(() => {
          cell.textContent = 'Unavailable';
        });
    }
    return tile;
  }

  function compare(index) {
    const source = report?.fighters.find((f) => f.files?.['genpaku.sff'] === genpaku.before.sff);
    const archive = source && book(source);
    const effect = effects[index];
    const { action, line } = genpaku.before.affected.find((row) => row.action === effect.action);
    const observation = $('#effectObservation');
    observation.replaceChildren(el('strong', 'In IKEMEN GO · ' + effect.name + ' '));
    observation.append(
      'The original red arc disappeared after tick 14. In the test copy, ' +
        (action === 11340
          ? 'it followed the falling projectile through tick 16 before the next loop.'
          : 'it stayed visible through tick 16. The blast ended on schedule.'),
    );
    const jump = $('#jumpLine');
    const row = source?.visual.frames?.find(([a, n]) => a === action && n === line);
    jump.hidden = !row || ![genpaku.before.air, genpaku.after.air].includes(source?.files?.['genpaku.air']);
    jump.textContent = 'Inspect line ' + line + ' →';
    jump.onclick = () => {
      const idx = report?.fighters.indexOf(source);
      if (!(idx >= 0) || !row) return;
      if (active !== source) selectFighter(idx);
      showTab('frames');
      pick(row[2], row);
      window.addEventListener(
        'hashchange',
        () => {
          $('#stage').scrollIntoView({ block: 'center' });
          $('#line').focus({ preventScroll: true });
        },
        { once: true },
      );
      location.hash = 'inspect';
    };
    Array.from(choices.children).forEach((b, i) => pressed(b, i === index));
    $('#sourceLine').textContent =
      'genpaku.air  ·  Action ' + action + '  ·  Line ' + line + '  ·  2 ticks per frame';
    strip.replaceChildren();
    for (const before of [true, false]) {
      const row = el('div', '', before ? 'original' : 'repaired');
      const end = before ? '1300,9' : '1300,8';
      const caption = el('div', '', 'frameLabel');
      caption.append(el('b', before ? 'Before' : 'After'), el('code', end + ', 0,0, 2'));
      row.append(
        caption,
        frame('1300,7', archive, false),
        frame('1300,8', archive, false),
        frame(end, archive, before),
      );
      strip.append(row);
    }
    $('#spriteNote').textContent = archive
      ? 'Sprite previews from the loaded archive. The repeated drawing fills the final slot.'
      : 'Showing sprite keys. Load the matching Genpaku folder in the inspector to see the original effect artwork here.';
  }

  effects.forEach(({ name }, i) => choices.append(button(name, () => compare(i))));
  return (hash) => {
    const showEffects = hash === '#genpaku';
    $('#throwLesson').hidden = !hash || showEffects;
    $('#effectLesson').hidden = !showEffects;
    for (const link of document.querySelectorAll('.lessons a')) {
      if (link.hash === (showEffects ? '#genpaku' : '#tavi')) link.setAttribute('aria-current', 'page');
      else link.removeAttribute('aria-current');
    }
    if (!showEffects) $('#effectLesson video')?.pause();
    if (showEffects) compare(0);
    else {
      strip.replaceChildren();
      $('#jumpLine').onclick = null;
    }
  };
})();
