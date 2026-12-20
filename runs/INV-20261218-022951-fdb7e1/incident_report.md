# Incident report: case C0306

- Investigation: `INV-20261218-022951-fdb7e1` (standard)
- **Decision: attack**, suspected class **ddos**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- src_ip_bytes is 40.0 (below benign p05 of 81.0) [E2.9]
- conn_state_S1 is rare in benign traffic (deviation_score: 0.965) [E2.5]
- history_Sh is rare in benign traffic (deviation_score: 0.918) [E2.6]

## Model evidence
Explained class: ddos; output scale: probability [E4.1]
- Supporting features: src_ip_bytes, history_Sh, src_bytes, conn_state_S1, dst_bytes, conn_state_SF, conn_state_REJ, history_Sr
- Opposing features: none

## Security interpretation
- DDoS attacks in 5G O-RAN often involve high traffic volume and resource exhaustion [E5.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)
- Network denial of service degrades availability by flooding targets with traffic [E5.2; passages KB-T1498]
  - Source KB-T1498: MITRE ATT&CK T1498 Network Denial of Service (https://attack.mitre.org/techniques/T1498/)

## Alternative explanations
- Benign traffic with unusual characteristics

## Uncertainty and limitations
- Predicted score: 0.9999 (high confidence in model prediction)
- SHAP explains model behavior, not real-world causes

## Recommended response
Block traffic from src_ip_bytes=40.0 to mitigate DDoS

## Execution summary
Latency 1029.79 s, 6 LLM calls, 5 tool calls, 16800+1425 tokens, peak memory 155.4 MB, stop: final_answer.