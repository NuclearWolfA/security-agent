# Incident report: case C0316

- Investigation: `INV-20261219-001036-c6e3c2` (standard)
- **Decision: insufficient_evidence**, suspected class **bruteforce**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- duration=332.4347 [E1.1]
- src_bytes=3935.0 [E1.3]
- http_trans_depth=0.0 [E1.4]

## Model evidence
Explained class: bruteforce; output scale: probability [E3.1, E5.1]
- Supporting features: dst_bytes, duration, conn_state_SF
- Opposing features: http_trans_depth, is_file_transfered, duration

## Security interpretation
- Traffic resembles brute force attack with deviant duration and src_bytes [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign cause: legitimate load spike or misconfigured client retrying connections

## Uncertainty and limitations
- Classifier score is not certainty of the assessment
- Detector's top class is 'bruteforce' with high confidence, but SHAP explanation shows conflicting features

## Recommended response


## Execution summary
Latency 224.68 s, 6 LLM calls, 5 tool calls, 12202+711 tokens, peak memory 584.0 MB, stop: final_answer.