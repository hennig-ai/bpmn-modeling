# Vendored JavaScript layout library

`node_modules/` holds [bpmn-auto-layout](https://github.com/bpmn-io/bpmn-auto-layout)
by bpmn.io and its five runtime dependencies. The exporter calls it to replace the
coordinates produced by `scripts/bpmn_auto_layout.py`, because it routes edges around
obstacles instead of straight through them.

The library's own CLI (`dist/bpmn-auto-layout.js`) takes a single file. The exporter
uses `scripts/node_layout_batch.mjs` instead, which imports `layoutProcess` from
`dist/index.js` and lays out all files of one export in a single Node.js process. An
update must keep that export, or the batch script has to follow it.

## Provenance

| | |
|---|---|
| Version | `2.0.0-alpha.2` |
| Commit | `5e67a72e7caf028091d3d5eae98b9da270b88e56` |
| Source | `github:bpmn-io/bpmn-auto-layout` |
| Requires | Node.js >= 22.12 |
| Packages | `bpmn-auto-layout`, `bpmn-moddle`, `moddle`, `moddle-xml`, `saxen`, `min-dash` |
| License | MIT (all six packages) |

## Why a pinned commit and not the npm release

The published release `1.3.0` supports neither pools nor lanes. Run against a
collaboration it emits zero participant and zero lane shapes and drops the elements
inside them — measured on `001_Auftragsabwicklung_Fa_Osterath_und_Kunde.bpmn`: 6 nodes
and 10 edges lost. Lane, collaboration and message-flow support exists only on the
unreleased `main` branch, hence the commit pin. `2.0.0-alpha.2` is an alpha; treat an
update as a change that needs measuring, not as a routine bump.

`scripts/node_layout_engine.py` guards against a regression of that kind: a result
with fewer shapes or edges than the input is rejected and the built-in layout stands.

## Why vendored instead of installed on demand

Vendoring keeps the runtime requirement down to a single question — is `node` on the
PATH — with no npm and no network involved. An install at first use could fail while
Node.js is present, which would make the automatic fallback unpredictable.

Sourcemaps (`*.map`) were left out; they tripled the size and are not used at runtime.

## Updating

```bash
# in a scratch directory, not in this repository
npm init -y
npm install "github:bpmn-io/bpmn-auto-layout#<commit>"
```

Then copy the six package directories into `vendor/node_modules/`, omitting `*.map`,
and update the version and commit here as well as `LIBRARY_VERSION` and
`LIBRARY_COMMIT` in `scripts/node_layout_engine.py`.

Before committing an update, re-measure against a real collaboration model. Element
counts must stay identical, and edges running through shapes must stay at zero.
