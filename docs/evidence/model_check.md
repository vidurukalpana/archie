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
| 3 | llama3.2:1b | top 3 attributes (commit 6.1) | 15/15 | 3/15 | 1.1 s | fail |
| 4 | llama3.2:1b | top 3 + evidence quotes (commit 6.1) | 15/15 | 1/15 | 2.0 s | fail, undone |

Full run data: [attempt 1](model_check_llama3.2_1b.md), [attempt 2](model_check_llama3.2_1b_v2.md),
[attempt 3](model_check_llama3.2_1b_v3_top3.md), [attempt 4](model_check_llama3.2_1b_v4_evidence.md).

### Per case (attempts 1 and 2)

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

### Changes in commit 6.1

Each change was made on its own and checked with a full run.

**Attempt 3: top 3 attributes.** The model no longer rates all eight attributes.
It names the three most important ones in order, and code turns them into
weights 5, 4 and 3, with 0 for the rest.

**Attempt 4: evidence quotes.** For each signal, the model copies the words from
the requirements that show it; code sets the signal to true only if the quote
appears in the requirements. This change was undone, because results got worse.

| Case | Main signal found (3, 4) | First attribute is a weight-5 attribute (3, 4) |
|---|---|---|
| Online exam | 4/5, 3/5 | 0/5, 0/5 (scalability chosen first) |
| IoT monitoring | 5/5, 0/5 | 3/5, 2/5 |
| Payroll | 0/5, 1/5 | 4/5, 5/5 |

Why the evidence quotes failed, from the raw replies:

- The model rephrased good evidence, e.g. "the system runs on the last working
  day of each month", so the exact-text check rejected it.
- It put real quotes under the wrong signal, e.g. "sensors send new readings
  every few seconds" as `request_response`, which the check accepted.

## Findings

- The reply format is reliable: every reply was valid JSON, with no retries.
- Rating all eight attributes does not work: the model rates most of them 5 and
  ignored the "at most two" rule. Choosing the top three works better (attempt 3).
- For the online exam, the model picks scalability first instead of availability
  or security.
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
- Commit 6.1 keeps the top 3 attributes change (attempt 3) and the true/false
  signals. The result is still below the limit, so the analysis is only a
  starting point for the user to correct.
