# Model check: llama3.2:1b

Date: 2026-12-24 16:28

| Measure | Result | Limit | Pass |
|---|---|---|---|
| Valid JSON (after one retry) | 15/15 | 14 | yes |
| Main signal and a top attribute | 1/15 | 12 | no |
| Average time per run | 1.4 s | | |

## Runs

| Case | Run | Valid | Retries | Correct | Time | Weights | Signals true | Error |
|---|---|---|---|---|---|---|---|---|
| online_exam | 1 | yes | 0 | yes | 2.0 s | performance 4, scalability 5, availability 4, security 5, modifiability 4, testability 5, interoperability 3, simplicity 1 | request_response, small_team |  |
| online_exam | 2 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 5, simplicity 4 | request_response, small_team |  |
| online_exam | 3 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 4, simplicity 4 | request_response, small_team |  |
| online_exam | 4 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, small_team |  |
| online_exam | 5 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 4, testability 5, interoperability 4, simplicity 1 | request_response, small_team |  |
| iot_monitoring | 1 | yes | 0 | no | 1.5 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream |  |
| iot_monitoring | 2 | yes | 0 | no | 1.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, many_legacy_systems |  |
| iot_monitoring | 3 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, many_legacy_systems |  |
| iot_monitoring | 4 | yes | 0 | no | 1.5 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream |  |
| iot_monitoring | 5 | yes | 0 | no | 1.3 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, event_stream, many_legacy_systems |  |
| payroll | 1 | yes | 0 | no | 1.4 s | performance 1, scalability 1, availability 1, security 5, modifiability 1, testability 1, interoperability 1, simplicity 0 | request_response, small_team |  |
| payroll | 2 | yes | 0 | no | 1.4 s | performance 5, scalability 0, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response |  |
| payroll | 3 | yes | 0 | no | 1.2 s | performance 4, scalability 1, availability 1, security 5, modifiability 2, testability 5, interoperability 1, simplicity 4 | request_response, small_team, central_control |  |
| payroll | 4 | yes | 0 | no | 1.4 s | performance 5, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 5 | request_response, small_team |  |
| payroll | 5 | yes | 0 | no | 1.2 s | performance 1, scalability 5, availability 5, security 5, modifiability 5, testability 5, interoperability 5, simplicity 0 | request_response, small_team, central_control |  |
