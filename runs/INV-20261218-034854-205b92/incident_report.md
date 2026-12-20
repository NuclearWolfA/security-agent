# Incident report: case C0185

- Investigation: `INV-20261218-034854-205b92` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: low
- Validation: PASSED; investigation complete

## Key findings
- conn_state REJ is rare in benign traffic (deviation score 1.0) [E4.1]
- src_ip_bytes is below benign p05 (60.0 vs. 81.0) [E4.3]
- duration is below benign p05 (0.0001 vs. 0.0003) [E4.4]

## Model evidence
Explained class: probe; output scale: probability [E3.1]
- Supporting features: conn_state_REJ, duration, history_Sr
- Opposing features: src_bytes, dst_bytes

## Security interpretation
- Probe attacks in 5G O-RAN testbeds involve short-lived connections with unusual conn_state and history values [E5.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with rare conn_state values
- Data capture anomaly

## Uncertainty and limitations
- The model predicts probe with 53.55% confidence, which is below the 60% threshold for high confidence
- Probe classification confidence (53.55%) is low
- Limited knowledge on specific probe attack patterns in this case

## Recommended response
Monitor for additional probe attempts and validate with network logs

## Execution summary
Latency 955.44 s, 6 LLM calls, 5 tool calls, 18874+1163 tokens, peak memory 207.9 MB, stop: final_answer.