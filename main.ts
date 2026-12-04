// WorldBrief V2 — news-image-20261204 entry (Node 22, standard library only).
// Copies the pre-rendered entry.png beside this file into the output
// directory and nothing else: no network, no randomness, so two runs
// produce identical bytes.
//
// Local run: mkdir -p out && MAKEFUN_OUTPUT_DIR=out node main.ts

import { copyFileSync, fstatSync, openSync, readSync, closeSync } from 'node:fs';
import { join } from 'node:path';

const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const src = new URL('./entry.png', import.meta.url);
copyFileSync(src, join(outDir, 'entry.png'));

// Small local gate report (stderr only): the real gate runs server-side.
const fd = openSync(src, 'r');
try {
  const bytes = fstatSync(fd).size;
  const head = Buffer.alloc(Math.min(bytes, 32));
  readSync(fd, head, 0, head.length, 0);
  const isPng = head.length >= 24 && head[0] === 0x89 && head[1] === 0x50
    && head[2] === 0x4e && head[3] === 0x47;
  const width = isPng ? head.readUInt32BE(16) : 0;
  const height = isPng ? head.readUInt32BE(20) : 0;
  if (bytes > 1048576) console.error(`picture cap: entry.png is ${bytes} bytes (max 1048576)`);
  if (!isPng) console.error('picture: entry.png is not a PNG');
  else if (width > 1024 || height > 1024) console.error(`picture cap: entry.png is ${width}x${height} (max 1024x1024)`);
} finally {
  closeSync(fd);
}
