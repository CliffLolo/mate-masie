# shop

A small web shop.

- `packages/api` is the HTTP API, `packages/web` the site.
- `legacy/billing` is the old billing code.
- `src/gen` is generated; `src/jobs` runs background jobs.
- Tests run with `node --test tests/`.
- Unit tests use Vitest, not Jest. Why: Jest took nine minutes on CI.
