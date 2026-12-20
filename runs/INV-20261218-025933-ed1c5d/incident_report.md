# Incident report: case C0169

- Investigation: `INV-20261218-025933-ed1c5d` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: medium
- Validation: PASSED; investigation complete

## Key findings
- conn_state is 'REJ' (rare in benign traffic) [E1.5]
- history is 'Sr' (rare in benign traffic) [E1.6]
- src_ip_bytes is below benign p05 (44.0 vs. 81.0) [E1.9]

## Model evidence
Explained class: probe; output scale: probability [E3.1]
- Supporting features: conn_state_REJ, history_Sr, dst_ip_bytes, src_pkts, src_bytes, src_ip_bytes, dst_pkts, dst_bytes
- Opposing features: none

## Security interpretation
- Probe attacks in 5G O-RAN involve scanning for open ports and services [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusual service labels (e.g., service='-' could be a mislabeled benign connection)

## Uncertainty and limitations
- Predicted class probability 0.9782 (high confidence)
- SHAP attributions don't indicate real-world cause, only model behavior

## Recommended response
Monitor for further probe activity and block suspicious IPs

## Execution summary
Latency 780.98 s, 5 LLM calls, 4 tool calls, 14262+1007 tokens, peak memory 157.5 MB, stop: final_answer.