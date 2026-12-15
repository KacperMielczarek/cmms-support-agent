# Evaluation results - mode: `gemini`

Tickets: 30

| Metric | Result |
|---|---|
| Category accuracy | 97% (29/30) |
| Priority accuracy (exact) | 93% (28/30) |
| Priority within ±1 level | 100% (30/30) |
| Escalation decision accuracy | 87% (26/30) |
| Missed escalations (answered, should escalate) | 10% (1/10) |
| Unneeded escalations (escalated, could answer) | 15% (3/20) |
| Correct source cited (of answered tickets) | 100% (17/17) |
| Model | gemini-3.1-flash-lite |
| Tokens (input / output) | 24,407 / 4,342 |

## Errors per ticket

| Ticket | Category | Priority | Escalation | Citation |
|---|---|---|---|---|
| T04 | **wrong** | ok | ok | - |
| T18 | ok | ok | **wrong** | - |
| T20 | ok | ok | **wrong** | - |
| T22 | ok | **wrong** | ok | ok |
| T24 | ok | **wrong** | ok | ok |
| T25 | ok | ok | **wrong** | - |
| T29 | ok | ok | **wrong** | - |
