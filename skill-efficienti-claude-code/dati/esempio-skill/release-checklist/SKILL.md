---
name: release-checklist
description: "Use when preparing a release or a changelog entry: turns merged changes into a short, checked release note."
allowed-tools: "Read, Grep, Bash(git log:*)"
---

# Release checklist

Build a release note from what was actually merged, then check it against the
list before sending it anywhere.

1. Read the commit range with `git log --oneline <last-tag>..HEAD`.
2. Drop commits that do not change behaviour (docs only, formatting, ci).
3. Group what is left under `### Added`, `### Changed`, `### Fixed`.
4. Write every item as one line: verb first, no ticket numbers in the text.
5. Follow the format in `references/format.md`; keep the note under 15 lines.
6. Check the note against the list in `references/format.md` before pasting it.

## Example

Input: three merges (`add retry to fetcher`, `fix typo in README`, `bump ruff`).

Expected output:

```
### Added
- Retry failed fetches up to three times

### Changed
- Update ruff to 0.9
```

If a change touches a public command, add one `### Removed` line naming the
old command. Never invent a change that is not in the commit range.
