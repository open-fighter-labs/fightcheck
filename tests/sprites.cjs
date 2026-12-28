// Synthetic pixel fixtures. Run with node --test tests/sprites.cjs (Node 18+).
const { test } = require('node:test');
const assert = require('node:assert/strict');
const { readFileSync } = require('node:fs');
const { runInNewContext } = require('node:vm');
const source = readFileSync(require.resolve('../fightcheck/ui/sprites.js'), 'utf8');
const sprites = runInNewContext(source + '\nSpriteBook', { atob });

function legacy() {
  const bytes = Buffer.alloc(512);
  bytes[15] = 1;
  const legacy = [];
  const pcx = Buffer.alloc(128);
  pcx.set([10, 5, 1, 8]);
  pcx[8] = 2;
  pcx[65] = 1;
  pcx[66] = 4;
  const palette = Buffer.alloc(768);
  palette.set([1, 2, 3, 4, 5, 6]);
  const first = Buffer.concat([pcx, Buffer.from([0, 194, 1, 0, 12]), palette]);
  const second = Buffer.concat([pcx, Buffer.from([1, 194, 0, 0])]);
  legacy.push([0, 0, 1, 0, 512, first.length, 0, 0]);
  legacy.push([0, 1, -4, 7, 512 + first.length, second.length, 0, 1]);
  legacy.push([0, 2, -2, 5, 0, 0, 1, 0]);
  const act = Buffer.alloc(768);
  act.set([8, 9, 10], 762);
  return sprites.open({
    sff: Buffer.concat([bytes, first, second]).toString('base64'),
    legacy,
    palettes: { pal1: { name: 'one.act', data: act.toString('base64') } },
  });
}

async function paint(book, key, palette, mask) {
  let pixels;
  const canvas = {
    getContext: () => ({
      createImageData: (w, h) => ({ data: new Uint8Array(w * h * 4) }),
      putImageData: ({ data }) => {
        pixels = [...data];
      },
    }),
  };
  const info = await book.paint(canvas, key, palette, mask);
  return { pixels, info };
}

test('PCX runs skip row padding and preserve transparency', async () => {
  const { pixels } = await paint(legacy(), '0,0');
  assert.deepEqual(pixels, [1, 2, 3, 0, 4, 5, 6, 255, 4, 5, 6, 255]);
});

test('links retain axes, share palette and accept reversed ACT colors', async () => {
  const book = legacy();
  const { pixels, info } = await paint(book, '0,2', '', false);
  assert.deepEqual([info.x, info.y], [-2, 5]);
  assert.deepEqual(pixels, [4, 5, 6, 255, 1, 2, 3, 255, 1, 2, 3, 255]);
  assert.deepEqual((await paint(book, '0,1', 'pal1')).pixels.slice(0, 4), [8, 9, 10, 255]);
  await assert.rejects(paint(book, '1,1'), /Missing sprite/);
});

function v2(format, stream) {
  const buf = Buffer.alloc(144 + stream.length);
  buf[15] = 2;
  for (const [offset, value] of [
    [36, 80],
    [40, 1],
    [44, 108],
    [48, 1],
    [52, 124],
    [96, 16],
    [100, 4 + stream.length],
    [120, 16],
  ]) {
    buf.writeUInt32LE(value, offset);
  }
  buf[84] = 3;
  buf[86] = 1;
  buf[94] = format;
  buf[95] = 8;
  buf.set([1, 2, 3, 255], 128);
  buf[140] = 3;
  buf.set(stream, 144);
  return sprites.open({ sff: buf.toString('base64') });
}

test('RLE8, RLE5 and LZ5 produce the expected pixels and reject malformed runs', async () => {
  for (const [format, stream] of [
    [2, [67, 1]],
    [3, [2, 128, 1]],
    [4, [2, 33, 1, 0]],
  ]) {
    const { pixels } = await paint(v2(format, stream), '0,0');
    assert.deepEqual(pixels, [1, 2, 3, 255, 1, 2, 3, 255, 1, 2, 3, 255]);
  }
  await assert.rejects(paint(v2(2, [68, 1]), '0,0'), /Invalid sprite/);
  await assert.rejects(paint(v2(4, [1, 1, 1]), '0,0'), /Invalid sprite/);
});
