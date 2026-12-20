# Incident report: case C0299

- Investigation: `INV-20261218-011452-9d2276` (standard)
- **Decision: attack**, suspected class **bruteforce**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- Service is 'ftp' (rare in benign traffic) [E2.4]
- Detector predicts bruteforce with 99.94% confidence [E3.1]
- SHAP shows service='ftp' and low byte values support bruteforce [E4.1]

## Model evidence
Explained class: bruteforce; output scale: probability [E4.1]
- Supporting features: service_ftp, dst_bytes, src_bytes, conn_state_SF, service_-, http_trans_depth, duration, src_ip_bytes
- Opposing features: none

## Security interpretation
- Bruteforce attacks in O-RAN testbeds involve repeated login attempts against services like FTP [E5.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Misconfigured client retrying connections
- Legitimate load spike

## Uncertainty and limitations
- Classifier score 0.9994 indicates high confidence but not absolute certainty
- SHAP does not indicate real-world cause, only model behavior
- No direct evidence of failed login attempts

## Recommended response
Block FTP service and implement rate limiting on login attempts

## Execution summary
Latency 883.84 s, 6 LLM calls, 5 tool calls, 16717+1208 tokens, peak memory 174.8 MB, stop: final_answer.