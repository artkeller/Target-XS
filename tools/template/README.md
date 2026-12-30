# {{title}}

<!-- Version: P1V1R1 | Magic: {{ID}}-P1V1R1-{{date}} | ID: P={{ID}} U=<login at runtime> | {{copyright}} -->

An app for every ESP32 display board that Target-XS knows and that has what the app asks for.

| file | what |
|---|---|
| `requires.yaml` | what the app asks of a board, and how its page is arranged |
| `main/main.c` | what happens |

## See it

From the folder of Target-XS: `./factory.sh studio <this folder>` (Windows: `factory.cmd studio <this folder>`).

## On a board

`./build.sh --app <this folder> --all`, then `./factory.sh flash --app <this folder>`.

{{copyright}}
