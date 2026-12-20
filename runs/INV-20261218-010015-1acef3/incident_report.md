# Incident report: case C0316

- Investigation: `INV-20261218-010015-1acef3` (standard)
- **Decision: attack**, suspected class **bruteforce**
- Severity: medium
- Validation: PASSED; investigation complete

## Key findings
- Long duration (332.43s) compared to benign median (16.5s) [E1.1]
- Rare history value 'ShADTadtTtFf' in benign traffic [E1.4]
- Small dst_bytes (3379.0) and src_bytes (3935.0) compared to benign medians [E1.5, E1.7]

## Model evidence
Explained class: bruteforce; output scale: probability [E3.1]
- Supporting features: dst_bytes, http_trans_depth, duration, conn_state_SF, src_bytes, is_file_transfered
- Opposing features: none

## Security interpretation
- Bruteforce attacks in 5G O-RAN networks involve high-duration connections and unusual traffic patterns [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusually long connections

## Uncertainty and limitations
- Classifier score: 0.6576 (not certainty of the assessment)
- SHAP explains model behaviour, not real-world cause

## Recommended response
Block the connection and monitor for further activity

## Execution summary
Latency 872.18 s, 5 LLM calls, 4 tool calls, 14644+1129 tokens, peak memory 175.7 MB, stop: final_answer.