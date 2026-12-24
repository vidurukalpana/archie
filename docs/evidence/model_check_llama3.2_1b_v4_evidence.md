# Model check: llama3.2:1b

Date: 2026-12-24 19:01

| Measure | Result | Limit | Pass |
|---|---|---|---|
| Valid JSON (after one retry) | 15/15 | 14 | yes |
| Main signal and a top attribute | 1/15 | 12 | no |
| Average time per run | 2.0 s | | |

## Runs

| Case | Run | Valid | Retries | Correct | Time | Weights | Signals true | Error |
|---|---|---|---|---|---|---|---|---|
| online_exam | 1 | yes | 0 | no | 2.0 s | performance 0, scalability 5, availability 3, security 4, modifiability 0, testability 0, interoperability 0, simplicity 0 | request_response, event_stream, small_team, central_control |  |
| online_exam | 2 | yes | 0 | no | 1.9 s | performance 0, scalability 5, availability 0, security 4, modifiability 0, testability 3, interoperability 0, simplicity 0 | request_response, event_stream, small_team, central_control |  |
| online_exam | 3 | yes | 0 | no | 1.8 s | performance 0, scalability 3, availability 0, security 4, modifiability 0, testability 0, interoperability 0, simplicity 5 | event_stream, scheduled_batch, small_team, central_control |  |
| online_exam | 4 | yes | 0 | no | 1.5 s | performance 0, scalability 3, availability 0, security 4, modifiability 0, testability 0, interoperability 0, simplicity 5 | request_response, event_stream, small_team, central_control |  |
| online_exam | 5 | yes | 0 | no | 1.7 s | performance 0, scalability 5, availability 0, security 3, modifiability 0, testability 4, interoperability 0, simplicity 0 | event_stream, small_team, central_control |  |
| iot_monitoring | 1 | yes | 0 | no | 1.6 s | performance 0, scalability 3, availability 0, security 4, modifiability 0, testability 0, interoperability 0, simplicity 5 |  |  |
| iot_monitoring | 2 | yes | 0 | no | 2.1 s | performance 0, scalability 0, availability 5, security 0, modifiability 4, testability 0, interoperability 3, simplicity 0 | small_team |  |
| iot_monitoring | 3 | yes | 0 | no | 2.3 s | performance 0, scalability 5, availability 0, security 4, modifiability 0, testability 3, interoperability 0, simplicity 0 | small_team, independent_teams, central_control |  |
| iot_monitoring | 4 | yes | 0 | no | 1.6 s | performance 0, scalability 5, availability 0, security 4, modifiability 0, testability 3, interoperability 0, simplicity 0 |  |  |
| iot_monitoring | 5 | yes | 0 | no | 3.6 s | performance 0, scalability 0, availability 5, security 0, modifiability 3, testability 0, interoperability 4, simplicity 0 |  |  |
| payroll | 1 | yes | 0 | yes | 2.9 s | performance 0, scalability 0, availability 0, security 5, modifiability 0, testability 4, interoperability 0, simplicity 3 | request_response, event_stream, scheduled_batch, small_team, central_control |  |
| payroll | 2 | yes | 0 | no | 2.0 s | performance 0, scalability 0, availability 0, security 5, modifiability 0, testability 3, interoperability 0, simplicity 4 | request_response, event_stream |  |
| payroll | 3 | yes | 0 | no | 2.0 s | performance 0, scalability 0, availability 0, security 5, modifiability 0, testability 3, interoperability 0, simplicity 4 | request_response, event_stream |  |
| payroll | 4 | yes | 0 | no | 2.0 s | performance 0, scalability 0, availability 0, security 5, modifiability 0, testability 3, interoperability 0, simplicity 4 | request_response, event_stream |  |
| payroll | 5 | yes | 0 | no | 1.8 s | performance 0, scalability 0, availability 0, security 5, modifiability 0, testability 3, interoperability 0, simplicity 4 | event_stream, small_team, central_control |  |
