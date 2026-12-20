# Incident report: case C0185

- Investigation: `INV-20261219-005338-cd1d0b` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- src_bytes=0.0, deviation_score=-1.0 [E1.1]
- duration=0.0001, deviation_score=-0.129 [E1.4]
- conn_state_REJ=1.0, shap=0.08655 [E3.1]

## Model evidence
Explained class: None; output scale: None [none cited]
- Supporting features: none
- Opposing features: none

## Security interpretation

## Alternative explanations
- benign

## Uncertainty and limitations
- detector score is not certainty of the assessment
- insufficient evidence for precise attack type
- detector's score is not certainty

## Recommended response
monitor for potential escalation or further attack patterns

## Execution summary
Latency 173.19 s, 5 LLM calls, 4 tool calls, 8920+575 tokens, peak memory 182.3 MB, stop: final_answer.