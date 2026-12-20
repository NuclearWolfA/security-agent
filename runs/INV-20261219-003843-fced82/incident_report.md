# Incident report: case C0169

- Investigation: `INV-20261219-003843-fced82` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- duration: 0.0001 [E1.4]
- src_bytes: 0.0 [E1.1]
- conn_state_REJ: 1.0 [E3.1]

## Model evidence
Explained class: None; output scale: None [none cited]
- Supporting features: none
- Opposing features: none

## Security interpretation

## Alternative explanations
- duration deviation may indicate anomaly

## Uncertainty and limitations
- Model confidence is high, but 'duration' deviation raises potential anomaly concern.
- model confidence in 'probe' class is high but 'duration' deviation is suspicious

## Recommended response
Monitor duration deviation and investigate further.

## Execution summary
Latency 173.87 s, 5 LLM calls, 4 tool calls, 9131+566 tokens, peak memory 183.1 MB, stop: final_answer.