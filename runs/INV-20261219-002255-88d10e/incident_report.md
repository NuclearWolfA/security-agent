# Incident report: case C0112

- Investigation: `INV-20261219-002255-88d10e` (standard)
- **Decision: insufficient_evidence**, suspected class **ddos**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- src_bytes is significantly deviant (0.0 vs. benign median 45000.0) [E1.1]
- dst_bytes is significantly deviant (0.0 vs. benign median 1417569.0) [E1.2]
- duration is within benign range (37.6256 vs. benign median 16.5173) [E1.3]

## Model evidence
Explained class: None; output scale: None [none cited]
- Supporting features: none
- Opposing features: none

## Security interpretation

## Alternative explanations
- Deviant features may have benign causes like flash crowds or legitimate load spikes

## Uncertainty and limitations
- Classifier score is not certainty of the assessment
- Detector's confidence is high but deviant features may have benign causes

## Recommended response
Further investigation into deviant features is recommended.

## Execution summary
Latency 173.06 s, 5 LLM calls, 4 tool calls, 9046+578 tokens, peak memory 183.3 MB, stop: final_answer.