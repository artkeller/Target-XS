# What a file may contain

<!-- Version: P1V1R14 | Magic: TGXS-P1V1R14-20261228 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `app.schema.json` | the manifest of an app, `requires.yaml` |
| `board.schema.json` | a board file |
| `option.schema.json` | an added part |

## How it works

JSON Schema, strict: a word that is not listed is refused. So a typing error is found before the build and not on the board.

## How it connects

- `tools/tgxs.py` checks every file against it when it is read.
- The model for app writers (`docs/target-xs-model.md`) describes the manifest in words; `tests/test_apps.py` compares it with its sources.

## If you change something

- A new field: here first, with a `description`, then in the tool that reads it, then in the model (`python tools/mkmodel.py`).
- A field that is no longer read is taken out here as well.

## What not to touch

- Do not loosen `additionalProperties`. A field nobody checks is a field nobody can rely on.
- Do not make a new field required: manifests in other repositories would stop working.

(C) 2026 Thomas Walloschke, secon trust consult
