# AI declaration

<!-- Version: P1V1R20 | Magic: TGXS-P1V1R20-20270101 | ID: P=TGXS O=SECON-TC U=<login at runtime> | (C) 2027 Thomas Walloschke, secon trust consult -->

Deutsch: [AI-DECLARATION.de.md](AI-DECLARATION.de.md)

**I built Target-XS with the assistance of AI. This is a deliberate decision for this project. The AI is a tool. The responsibility for the contents of the project and for its decisions is mine.**

## Why with AI

I could have built this project on my own. I would not have started it on the side: the effort is far too large for that. With AI as a tool it became possible, and with more tests and documentation than one person finds time for beside the day job.

## Not a film set

Projects built like a Hollywood film set are turning up in masses: an impressive front, and nothing behind it. They annoy me too, and I reject them. I train people in working with AI myself. Target-XS is to be measured by the same standard: go behind the front and look.

## Who did what

| | me | the AI |
|---|---|---|
| Idea, goals, what is in and what is not | decided | asked, suggested |
| Research, before and during the work | asked several AIs, filtered their results, passed them on for assessment | researched; Claude checked the filtered results and proposed what to use |
| Concept and architecture | set the direction; approved, changed or rejected the proposals | worked out drafts, alternatives and recommendations |
| Code | requirements, decisions, acceptance | wrote most of it, to my instructions |
| Code review | **read almost all of it** and asked back wherever I suspected an error | checked its own work; looked into my questions and corrected the errors |
| Tests on the PC and in the emulator | demanded them and set the bar | wrote and ran them |
| Tests on real boards | **done by me, by hand, on my own boards** | wrote the test plan, evaluated my results |
| Documentation, English and German | requirements, corrections, acceptance | wrote most of it |
| Releases | released by me, each one | prepared them |

The tools:

| AI | used for |
|---|---|
| Claude (Anthropic) | concept, code, tests, documentation, quality assurance, assessment of the research |
| ChatGPT (OpenAI), Gemini (Google), DeepSeek, Qwen (Alibaba Cloud) | research before and during the work |
| Grok Imagine (xAI) | the background picture of the Clock, see [apps/clock](apps/clock/README.md) |

A picture made with Qwen was considered for the Clock and not used.

**The way of a result:** several AIs research, I filter, Claude assesses and proposes, I approve. Nothing goes in without my approval.

## Why you need not simply trust it

Code from an AI can look right and be wrong. So nothing here counts because the AI says so:

- **A person has read the code.** I have read almost all of it. Where I suspected an error I asked, and most of these questions led to a correction.
- **Tests are part of the repository.** You can run all of them yourself: [tests](tests/README.md).
- **Real boards have the last word.** What no real board has confirmed yet is marked as open in the [data sheet](docs/DATASHEET.md) and listed in the [test plan](docs/TESTPLAN.md).
- **Where a board's data comes from is written down:** measured, from the vendor, or derived.
- **Images can be rebuilt** byte for byte and come with a bill of materials.
- **Planned: board tests by the community**, so that more boards and more people confirm or refute what is written here.

## What the AI is not

- It is not the author of this project, and it does not decide or release anything.
- It is not in the product. No firmware and no tool of Target-XS contains an AI or talks to one. Writing your own app with an AI is offered, never needed.

## Why this declaration

It is a voluntary self-declaration, for full transparency. If you find a mistake, it is mine to fix: please open an issue.

Thomas Walloschke, secon trust consult, 2027-01-01

Claude, Anthropic, ChatGPT, OpenAI, Gemini, Google, DeepSeek, Qwen, Alibaba Cloud, Grok and xAI are names or trademarks of their owners. Target-XS is not connected with them.

(C) 2027 Thomas Walloschke, secon trust consult
