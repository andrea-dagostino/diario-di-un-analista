# Worked example

## Input

Range: `v1.2.0..HEAD`

```text
a1b2c3d  feat(report): add --json flag to report
b2c3d4e  docs: update README install steps
c3d4e5f  fix: crash when config file is empty
d4e5f6a  chore(deps): bump serde to 1.0.200
e5f6a7b  docs(api): add doc comments to client
f6a7b8c  refactor: rename --out to --output
a7b8c9d  test: add tests for json output
b8c9d0e  feat: support .toml config files
```

## Filtering

Dropped: `b2c3d4e` (docs only), `e5f6a7b` (doc comments only), `a7b8c9d`
(test only).

Kept: `a1b2c3d`, `c3d4e5f`, `d4e5f6a`, `f6a7b8c`, `b8c9d0e`.

## Output

```markdown
## v1.3.0 — 2025-03-14

### Added
- Add `--json` flag to `report`
- Support `.toml` config files

### Changed
- **Breaking:** Rename `--out` to `--output`
- Upgrade `serde` to 1.0.200

### Fixed
- Fix crash when the config file is empty
```
