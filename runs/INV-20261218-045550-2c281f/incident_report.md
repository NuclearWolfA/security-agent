# Incident report: case C0184

- Investigation: `INV-20261218-045550-2c281f` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: low
- Validation: PASSED; investigation complete

## Key findings
- conn_state is REJ (rare in benign traffic) [E1.5]
- history is Sr (rare in benign traffic) [E1.6]
- src_ip_bytes is below benign p05 (60.0 vs. 81.0) [E1.9]

## Model evidence
Explained class: probe; output scale: probability [E3.1]
- Supporting features: conn_state_REJ, history_Sr, duration, dst_ip_bytes, src_bytes, src_pkts, dst_bytes
- Opposing features: src_ip_bytes

## Security interpretation
- Probe attacks in 5G O-RAN involve scanning for open ports [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusual service configuration

## Uncertainty and limitations
- 60.27% model confidence, not certainty
- SHAP does not indicate real-world cause

## Recommended response
Monitor for further probe activity; implement port scanning detection

## Execution summary
Latency 780.74 s, 5 LLM calls, 4 tool calls, 14224+1026 tokens, peak memory 183.1 MB, stop: final_answer.