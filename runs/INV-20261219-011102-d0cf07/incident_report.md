# Incident report: case C0230

- Investigation: `INV-20261219-011102-d0cf07` (standard)
- **Decision: insufficient_evidence**, suspected class **probe**
- Severity: medium
- Validation: PASSED; investigation incomplete

## Key findings
- duration: 0.0 (below benign p05) [E1.4]
- src_bytes: 0.0 (below benign median) [E1.1]

## Model evidence
Explained class: None; output scale: None [none cited]
- Supporting features: none
- Opposing features: none

## Security interpretation

## Alternative explanations
- probe prediction may be incorrect due to conflicting feature values

## Uncertainty and limitations
- Classifier score is not certainty of the assessment
- Insufficient evidence to confirm attack status
- SHAP explanation may not reflect real-world causes

## Recommended response
Further investigation required

## Execution summary
Latency 116.74 s, 4 LLM calls, 3 tool calls, 6184+383 tokens, peak memory 640.1 MB, stop: final_answer.