# The prompt for an AI that writes an app

<!-- Version: P1V1R19 | Magic: TGXS-P1V1R19-20261230 | ID: P=TGXS O=SECON-TC U=<login at runtime> -->

> **For developers.** This explains the folder you are in, not the project. The project: [README](../README.md)

## What is here

| file | what |
|---|---|
| `app-prompt.md` | English |
| `app-prompt.de.md` | German |

## How it works

Part A is fixed: the rules, the order of work, what to deliver. Part B is for the person: what the app shall do. The AI gets one attachment, `docs/target-xs-model.md`, and needs no access to this repository.

In step 1 the AI answers six questions about the model. The answers, for you: a) `sources` (3); b) `ws43b` (5); c) it is 0 wide and hidden (6, 9); d) 0 to 255 (8);
e) it must not go away or change: it is not copied (9); f) false, and all numbers 0 (10). If one is wrong or missing, the AI has not kept the whole file: start a new chat, or take an AI with a longer memory.

## How it connects

- The model is made by `tools/mkmodel.py` from the headers, the schema and the app the studio begins with. `docs/target-xs-examples.md` has larger apps; the AI asks for it when it needs one.
- What the AI delivers goes through the same tools as any app: `fits`, `studio`, `preview`, `build.sh --app`.

## If you change something

- Change both languages together.
- Try it: a fresh chat with an AI that does not know the project, prompt and model only. What it asks or gets wrong is what is missing.

## What not to touch

- No facts about boards here. They stand in the model, which is generated; a copy grows old.

(C) 2026 Thomas Walloschke, secon trust consult
