---
name: changelog-entry
description: Writes a changelog entry from a git commit range, grouping the merged commits under Added, Changed and Fixed with one line each and dropping docs-only commits. Use when asked to write, draft or update a changelog entry, release notes or "what changed" summary for a range of commits or between two tags.
allowed-tools: Bash(git log:*), Bash(git show:*), Bash(git diff:*), Bash(git tag:*), Read, Edit, Write
---

# Changelog entry

Turn a range of git history into a short, user-facing changelog entry with three
sections: **Added**, **Changed**, **Fixed**.

## 1. Determine the range

Use the range the user gave you (for example `v1.2.0..HEAD` or `main..release`).
If they did not give one, pick it in this order:

1. `<latest-tag>..HEAD` — `git describe --tags --abbrev=0`
2. `HEAD~20..HEAD` if the repository has no tags

State the range you used in your reply so the user can correct it.

## 2. Collect the commits

```bash
git log --no-merges --pretty=format:'%h%x09%s' --name-only <range>
```

This gives one commit per line with its subject, followed by the files it
touched. If the range contains merge commits and you want the merged branch
commits instead of the merge commits themselves, add `--first-parent` to walk
only the mainline, or drop `--no-merges` to see the merge commits. Prefer the
individual commits: they carry the better subjects.

## 3. Drop commits that are not user-facing

Drop a commit when **every** file it touched is documentation:

- `*.md`, `*.mdx`, `*.rst`, `*.txt`, `*.adoc`
- anything under `docs/`, `doc/`, `documentation/`
- `README*`, `CHANGELOG*`, `CONTRIBUTING*`, `LICENSE*`, `CODE_OF_CONDUCT*`
- comment-only or formatting-only changes to code

Also drop commits that change nothing a user can observe: test-only commits
(`tests/`, `*_test.*`, `*.spec.*`), CI config (`.github/`, `.gitlab-ci.yml`),
and pure tooling chores (`.editorconfig`, linter config, lockfile-only bumps).
When a commit mixes docs and code, keep it and classify it by the code change.

If a commit subject starts with a conventional-commit prefix, use it as a hint:
`docs:` → drop, `feat:` → Added, `fix:` → Fixed, `perf:` / `refactor:` /
`build:` / `chore:` → Changed (or drop if not user-facing), `test:` → drop.

## 4. Classify the rest

| Section | What goes there |
| --- | --- |
| **Added** | New features, new commands, new options, new endpoints, new files users interact with |
| **Changed** | Behaviour changes to existing features, renamed or removed options, dependency upgrades that matter, performance improvements, deprecations |
| **Fixed** | Bug fixes, crash fixes, incorrect-output fixes, security fixes |

If a commit could fit two sections, pick the one a user would look in first.
A breaking change goes in **Changed** and its line starts with `**Breaking:**`.

## 5. Write the lines

- One line per commit, in the imperative mood: "Add `--json` flag to `report`".
- No trailing period, no commit hash, no author, no file paths.
- Describe the effect on the user, not the implementation: "Fix crash when the
  config file is empty" rather than "Guard against nil config".
- Merge duplicate or near-duplicate commits into a single line.
- Keep each line under about 80 characters.
- Omit a section entirely if it has no entries.

## 6. Output

Print the entry in this shape:

```markdown
## v1.3.0 — 2025-03-14

### Added
- Add `--json` flag to `report`
- Support `.toml` config files

### Changed
- **Breaking:** Rename `--out` to `--output`
- Speed up `sync` by caching remote refs

### Fixed
- Fix crash when the config file is empty
```

Use the version and date the user asked for; otherwise use the tag at the end of
the range, or `## Unreleased` with today's date.

By default, print the entry and stop. Only write it to a file when the user asks
you to: prepend it to `CHANGELOG.md` above the most recent existing entry, or
insert it under an existing `## Unreleased` heading, keeping the file's current
heading style. Show the diff after editing.

See `references/example.md` for a worked example of input commits and the
resulting entry.
