# Incident report: case C0230

- Investigation: `INV-20261218-054252-92fde6` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: medium
- Validation: PASSED; investigation complete

## Key findings
- duration=0.0 (below benign p05) [E1.7]
- conn_state='S0' (rare in benign) [E1.3]
- probe predicted with 0.3907 confidence [E5.1]

## Model evidence
Explained class: probe; output scale: probability [E3.1]
- Supporting features: src_ip_bytes, src_pkts
- Opposing features: conn_state_S0, history_Sr, proto_udp, proto_tcp

## Security interpretation
- Probe attacks in O-RAN testbeds scan for open ports or services [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusually short duration

## Uncertainty and limitations
- 0.3907 is the model's prediction probability, not certainty
- SHAP does not indicate real-world cause

## Recommended response
Monitor for further probe activity; investigate S0 connection state

## Execution summary
Latency 665.56 s, 6 LLM calls, 5 tool calls, 13877+1000 tokens, peak memory 114.6 MB, stop: final_answer.