# Model check: llama3.2:1b

Date: 2026-12-24 16:21

| Measure | Result | Limit | Pass |
|---|---|---|---|
| Valid JSON (after one retry) | 15/15 | 14 | yes |
| Main signal and a top attribute | 0/15 | 12 | no |
| Average time per run | 1.4 s | | |

## Runs

| Case | Run | Valid | Retries | Correct | Time | Weights | Signals true | Error |
|---|---|---|---|---|---|---|---|---|
| online_exam | 1 | yes | 0 | no | 2.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 4, simplicity 3 | request_response, small_team |  |
| online_exam | 2 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 4, simplicity 5 | request_response, small_team |  |
| online_exam | 3 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 5, simplicity 4 | request_response, small_team |  |
| online_exam | 4 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 5, simplicity 4 | request_response, small_team |  |
| online_exam | 5 | yes | 0 | no | 1.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 5, simplicity 4 | request_response, small_team |  |
| iot_monitoring | 1 | yes | 0 | no | 1.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, small_team |  |
| iot_monitoring | 2 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, small_team |  |
| iot_monitoring | 3 | yes | 0 | no | 1.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, small_team |  |
| iot_monitoring | 4 | yes | 0 | no | 1.5 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, small_team, many_legacy_systems |  |
| iot_monitoring | 5 | yes | 0 | no | 1.5 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, small_team, many_legacy_systems |  |
| payroll | 1 | yes | 0 | no | 1.4 s | performance 4, scalability 4, availability 4, security 5, modifiability 4, testability 5, interoperability 4, simplicity 5 | many_legacy_systems |  |
| payroll | 2 | yes | 0 | no | 1.3 s | performance 4, scalability 4, availability 4, security 5, modifiability 2, testability 4, interoperability 3, simplicity 1 | request_response, small_team |  |
| payroll | 3 | yes | 0 | no | 1.3 s | performance 2, scalability 1, availability 3, security 4, modifiability 2, testability 4, interoperability 3, simplicity 1 | event_stream, small_team, many_legacy_systems |  |
| payroll | 4 | yes | 0 | no | 1.4 s | performance 4, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 4, simplicity 5 | request_response, small_team |  |
| payroll | 5 | yes | 0 | no | 1.4 s | performance 4, scalability 1, availability 4, security 5, modifiability 4, testability 5, interoperability 3, simplicity 4 | request_response, small_team |  |
