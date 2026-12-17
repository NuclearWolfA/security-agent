# Incident report: case C0002

- Investigation: `INV-20261216-181656-b0f5ac` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: low
- Validation: PASSED; investigation complete

## Key findings
- conn_state is REJ (rare in benign traffic, deviation_score=1.0) [E2.1]
- history is Sr (rare in benign traffic, deviation_score=1.0) [E2.2]
- detector predicts probe with 99.24% confidence [E3.1]

## Model evidence
Explained class: probe; output scale: probability [E4.1]
- Supporting features: conn_state_REJ, history_Sr, src_ip_bytes, dst_ip_bytes, src_bytes, src_pkts, dst_bytes
- Opposing features: conn_state_SF

## Security interpretation
- Probe attacks in 5G O-RAN testbeds are labeled as 'probe' in the NetsLab dataset [E5.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset description (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusual but common patterns (e.g., short-lived connections)

## Uncertainty and limitations
- Classifier score (0.9924) indicates high confidence but not certainty
- SHAP explains model behavior, not real-world cause; T1499 is more about DoS than probes

## Recommended response
Monitor for further probe activity and block REJ connections

## Execution summary
Latency 977.86 s, 6 LLM calls, 5 tool calls, 11389+1458 tokens, peak memory 320.2 MB, stop: final_answer.