# Incident report: case C0332

- Investigation: `INV-20261218-004636-c711ba` (standard)
- **Decision: attack**, suspected class **bruteforce**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- Service is FTP (rare in benign traffic) [E1.4]
- History value 'ShAdDaFf' indicates failed login attempts [E1.5]
- High confidence in bruteforce prediction (0.9993) [E2.1]

## Model evidence
Explained class: bruteforce; output scale: probability [E3.1]
- Supporting features: service_ftp, src_bytes, dst_bytes, conn_state_SF, service_-, history_ShAdDaFf, http_trans_depth, duration
- Opposing features: none

## Security interpretation
- FTP brute force attacks involve repeated failed login attempts targeting management services [E4.1; passages KB-T1110]
  - Source KB-T1110: MITRE ATT&CK T1110 Brute Force (https://attack.mitre.org/techniques/T1110/)
- The NetsLab dataset confirms FTP as a common target for brute force in 5G O-RAN environments [E4.2; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic with unusual service configuration (unlikely given high confidence)

## Uncertainty and limitations
- Classifier score (0.9993) indicates high confidence but not certainty of the attack
- SHAP explains model behavior, not the real cause of traffic

## Recommended response
Block FTP service and implement rate limiting for login attempts

## Execution summary
Latency 812.78 s, 5 LLM calls, 4 tool calls, 14409+1021 tokens, peak memory 243.2 MB, stop: final_answer.