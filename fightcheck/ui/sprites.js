// Bounded, lazy decoding of individual SFF images. No fighter scripts are read here.
const SpriteBook = (() => {
  const bytes = (data) =>
    typeof data === 'string' ? Uint8Array.from(atob(data), (c) => c.charCodeAt(0)) : data;
  function need(value, message = 'Invalid sprite data') {
    if (!value) throw Error(message);
  }
  function expand(src, size, format) {
    need([1, 2, 3, 4].includes(format), 'Compression not supported');
    const out = new Uint8Array(size);
    let i = 0,
      j = 0,
      flags = 0,
      bits = 0,
      extra = 0,
      parts = 0,
      packets = 0;
    const read = () => {
      need(i < src.length, 'Truncated sprite stream');
      return src[i++];
    };
    while (j < size) {
      let count = 1,
        value,
        distance = 0;
      if (format === 4) {
        // LZ5 groups eight packets per flag byte.
        if (!bits) {
          flags = read();
          bits = 8;
        }
        value = read();
        if (flags & 1) {
          if (value & 63) {
            count = (value & 63) + 1;
            extra = extra * 4 + (value >> 6);
            if (++parts === 4) {
              distance = extra + 1;
              parts = extra = 0;
            } else distance = read() + 1;
          } else {
            distance = value * 4 + read() + 1;
            count = read() + 3;
          }
        } else if (value >= 32) {
          count = value >> 5;
          value &= 31;
        } else count = read() + 8;
        bits--;
        flags >>= 1;
      } else if (format === 3) {
        if (packets) {
          value = read();
          count = (value >> 5) + 1;
          value &= 31;
          packets--;
        } else {
          count = read() + 1;
          const header = read();
          packets = header & 127;
          value = header & 128 ? read() : 0;
        }
      } else {
        value = read();
        if (format === 2 ? (value & 192) === 64 : value >= 192) {
          count = value & 63;
          value = read();
        }
      }
      need(distance <= j && j + count <= size && count > 0);
      for (let n = 0; n < count; n++) {
        out[j] = distance ? out[j - distance] : value;
        j++;
      }
    }
    return out;
  }
  function open(art) {
    const data = bytes(art.sff),
      view = new DataView(data.buffer);
    const u = (p) => view.getUint16(p, true),
      s = (p) => view.getInt16(p, true),
      d = (p) => view.getUint32(p, true);
    const entries = new Map(),
      rows = [],
      palettes = new Map();
    const span = (at, n) => {
      need(at >= 0 && at + n <= data.length);
      return data.subarray(at, at + n);
    };
    const add = (key, record) => {
      rows.push(record);
      if (!entries.has(key)) entries.set(key, record);
    };
    if (data[15] === 1) {
      let palette = null;
      for (const [g, id, x, y, at, len, link, shared] of art.legacy) {
        if (!len) {
          const original = rows[link];
          palette = original.palette;
          add(g + ',' + id, { ...original, x, y });
          continue;
        }
        const w = u(at + 8) - u(at + 4) + 1,
          h = u(at + 10) - u(at + 6) + 1;
        let end = at + len;
        if (len >= 897 && data[end - 769] === 12) {
          if (!shared || !palette) palette = span(end - 768, 768);
          end -= 769;
        } else if (!shared) palette = null;
        add(g + ',' + id, {
          x,
          y,
          w,
          h,
          stride: u(at + 66),
          palette,
          at: at + 128,
          len: end - at - 128,
          format: data[at + 2] === 1 ? 1 : 0,
          depth: 8,
          valid: data[at] === 10 && data[at + 3] === 8 && data[at + 65] === 1,
        });
      }
      for (const [k, p] of Object.entries(art.palettes)) {
        const raw = bytes(p.data),
          rgb = new Uint8Array(768);
        for (let i = 0; i < 256; i++) rgb.set(raw.subarray(765 - i * 3, 768 - i * 3), 3 * i);
        palettes.set(k, { name: p.name, rgb });
      }
    } else {
      const indexed = [];
      need(d(48) <= 65536 && d(44) + 16 * d(48) <= data.length, 'Invalid palette table');
      for (let i = 0; i < d(48); i++) {
        const p = d(44) + 16 * i,
          length = d(p + 12);
        let rgb;
        if (!length) rgb = indexed[u(p + 6)];
        else {
          const raw = span(d(52) + d(p + 8), length);
          rgb = new Uint8Array(768);
          for (let j = 0; j < Math.min(256, length / 4); j++) rgb.set(raw.subarray(j * 4, j * 4 + 3), 3 * j);
        }
        indexed.push(rgb);
        if (rgb && palettes.size < 32)
          palettes.set('p' + i, { name: 'Palette ' + u(p) + ',' + u(p + 2), rgb });
      }
      for (let i = 0; i < d(40); i++) {
        const p = d(36) + 28 * i,
          key = u(p) + ',' + u(p + 2),
          len = d(p + 20),
          x = s(p + 8),
          y = s(p + 10);
        const palette = indexed[u(p + 24)];
        if (!len) {
          const orig = rows[u(p + 12)];
          add(key, { ...orig, x, y, palette: palette || orig?.palette });
          continue;
        }
        const at = d(u(p + 26) & 1 ? 60 : 52) + d(p + 16);
        add(key, {
          w: u(p + 4),
          h: u(p + 6),
          stride: u(p + 4),
          format: data[p + 14],
          depth: data[p + 15],
          x,
          y,
          at,
          len,
          palette,
          valid: true,
        });
      }
    }
    async function paint(canvas, key, paletteKey, mask = true) {
      const entry = entries.get(key);
      need(entry, 'Missing sprite ' + key);
      const { w, h, x, y, at, len, stride, format, depth } = entry;
      need(
        entry.valid &&
          w > 0 &&
          stride >= w &&
          h > 0 &&
          w <= 4096 &&
          h <= 4096 &&
          stride * h <= 4194304 &&
          len <= 33554432,
        'Invalid or oversized sprite',
      );
      const ctx = canvas.getContext('2d');
      canvas.width = w;
      canvas.height = h;
      const raw = span(at, len);
      if ([10, 11, 12].includes(format)) {
        need(
          len >= 28 &&
            view.getUint32(at + 4) === 0x89504e47 &&
            view.getUint32(at + 20) === w &&
            view.getUint32(at + 24) === h,
        );
        const image = await createImageBitmap(new Blob([raw.subarray(4)], { type: 'image/png' }));
        ctx.drawImage(image, 0, 0);
        image.close();
        return { w, h, x, y };
      }
      const indexed = depth <= 8;
      const rgb = indexed ? palettes.get(paletteKey)?.rgb || entry.palette : null;
      if (indexed) need(rgb, 'Palette unavailable');
      const pixels = format ? expand(data[15] === 1 ? raw : raw.subarray(4), stride * h, format) : raw;
      const channels = indexed ? 1 : depth / 8;
      need([1, 3, 4].includes(channels) && pixels.length >= stride * h * channels);
      const frame = ctx.createImageData(w, h),
        out = frame.data,
        used = new Set();
      for (let j = 0; j < h; j++)
        for (let i = 0; i < w; i++) {
          const a = (j * stride + i) * channels,
            b = (j * w + i) * 4;
          const index = pixels[a],
            c = indexed ? index * 3 : a,
            colors = indexed ? rgb : pixels;
          out[b] = colors[c];
          out[b + 1] = colors[c + 1];
          out[b + 2] = colors[c + 2];
          out[b + 3] = indexed ? (mask && !index ? 0 : 255) : channels === 4 ? pixels[a + 3] : 255;
          if (indexed) used.add(index);
        }
      ctx.putImageData(frame, 0, 0);
      return { w, h, x, y, rgb, used };
    }
    return { entries, palettes, paint };
  }
  return { open };
})();
