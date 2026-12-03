#!/usr/bin/env node
// Rebuild web/player/ from player/src/. The built files are checked in, so
// playing needs only Python; run this after changing the player source.
//
//   cd player && npm install && npm run build
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { build } from 'vite';

const here = path.dirname(fileURLToPath(import.meta.url));
await build({
  root: here,
  configFile: false,
  base: '/player/',
  build: { outDir: path.join(here, '..', 'web', 'player'), emptyOutDir: true, sourcemap: false },
});
