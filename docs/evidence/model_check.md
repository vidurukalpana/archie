# Model check

Check from guide section 5.5: the first three test cases, five runs each (15 runs).
Each run calls both Analyse prompts (attribute weights and signals).

Pass limits:

- Valid JSON after at most one retry: at least 14 of 15 runs
- Correct: at least 12 of 15 runs find the case's main signal **and** give the
  highest weight to one of the case's weight-5 attributes

Main signal per case: `request_response` (online exam), `event_stream` (IoT
monitoring), `scheduled_batch` (payroll). A highest weight shared by more than
three attributes does not count, so rating everything 5 is not a pass.

## Results

| Attempt | Model | Prompts | Valid JSON | Correct | Avg. time per run | Result |
|---|---|---|---|---|---|---|
| 1 | llama3.2:1b | first version | 15/15 | 0/15 | 1.4 s | fail |
| 2 | llama3.2:1b | improved once | 15/15 | 1/15 | 1.4 s | fail |

Full run data: [attempt 1](model_check_llama3.2_1b.md), [attempt 2](model_check_llama3.2_1b_v2.md).

### Per case (both attempts)

| Case | Main signal found | Top weight on a weight-5 attribute | Attributes rated 5 per run |
|---|---|---|---|
| Online exam | 5/5, 5/5 | 5/5, 5/5 | 5 to 8 |
| IoT monitoring | 5/5, 5/5 | 5/5, 5/5 | always all 8 |
| Payroll | 0/5, 0/5 | 5/5, 5/5 | 1 to 8 |

### Prompt change for attempt 2

- Weights: "Give 5 to at most two attributes" and "Give 0 to attributes the
  requirements do not mention".
- Signals: clearer meanings with examples, e.g. `scheduled_batch`: "work runs at
  fixed times, such as nightly or monthly, while nobody waits", and "If the
  requirements do not mention it, answer false".

## Findings

- The reply format is reliable: every reply was valid JSON, with no retries.
- The weights do not separate important from unimportant attributes. The model
  rates most attributes 5 and ignored the "at most two" rule.
- `request_response` and `event_stream` are found every time, but
  `scheduled_batch` is never found for payroll.
- Wrong extra signals appear often, e.g. `request_response` for IoT and payroll.
- `llama3.2:3b` was not tested.

## Decision

**Keep `llama3.2:1b`.** It is the only model used in this project. `config.yaml`
is unchanged.

Consequences:

- Ranking is done by code, so a weak analysis does not change how styles are scored.
- The Review step matters: the user must check and correct the weights and
  signals before ranking.
- The Analyse prompts are improved further in commit 6.1.
