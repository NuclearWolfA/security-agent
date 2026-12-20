# Incident report: case C0255

- Investigation: `INV-20261218-021604-e2fc2d` (standard)
- **Decision: attack**, suspected class **ddos**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- conn_state_RSTO (1.0) and history_ShR (1.0) are rare in benign traffic (E1.5, E1.6) [E1.5, E1.6]
- Detector predicts ddos with 99.63% confidence (E2.1) [E2.1]
- SHAP shows supporting features for ddos (E3.1) [E3.1]

## Model evidence
Explained class: ddos; output scale: probability [E3.1]
- Supporting features: conn_state_RSTO, history_ShR, dst_bytes, src_pkts, dst_pkts
- Opposing features: src_bytes, http_trans_depth, files_total_bytes

## Security interpretation
- DDoS attacks in 5G O-RAN involve link saturation and high traffic volume (E4.2) [E4.2; passages KB-T1498]
  - Source KB-T1498: MITRE ATT&CK T1498 Network Denial of Service (https://attack.mitre.org/techniques/T1498/)

## Alternative explanations
- Benign traffic with unusual conn_state (e.g., temporary reset)

## Uncertainty and limitations
- Classifier score 0.9963 indicates high confidence, but not absolute certainty
- SHAP does not indicate real-world cause, only model behavior

## Recommended response
Block traffic from source IP with conn_state_RSTO and history_ShR; monitor for link saturation

## Execution summary
Latency 821.93 s, 5 LLM calls, 4 tool calls, 14284+1113 tokens, peak memory 154.4 MB, stop: final_answer.