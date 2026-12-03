# Player source

The browser player and design studio served at `/player/`. The built files in
`web/player/` are checked in, so playing needs only `python3 serve.py`. Rebuild after
changing anything in `player/src/` or in the shared modules it imports from `web/`:

```sh
cd player
npm install
npm run build
```

`src/lab-adapter.mjs` translates a design file into the player's drawing model. The
design file stays the authority: the adapter never infers a clue and never carries an
answer. An unsupported clue type throws.

Bundled with the build: React and React DOM (MIT), lucide-react (ISC), Ajv (MIT).
