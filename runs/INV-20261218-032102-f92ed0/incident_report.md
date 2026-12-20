# Incident report: case C0060

- Investigation: `INV-20261218-032102-f92ed0` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: low
- Validation: PASSED; investigation complete

## Key findings
- Connection state REJ (1.0) and history Sr (1.0) are rare in benign traffic [E2.5, E2.6]
- Detector predicts 'probe' with 99.99% confidence [E3.1]

## Model evidence
Explained class: probe; output scale: probability [E4.1]
- Supporting features: conn_state_REJ, history_Sr, dst_ip_bytes, src_bytes, src_pkts, src_ip_bytes, duration, dst_bytes
- Opposing features: none

## Security interpretation
- O-RAN probe attacks often show REJ connections and Sr history [E5.1, E5.2, E5.3; passages KB-DATASET, KB-ZEEK-CONNSTATE, KB-ZEEK-HISTORY]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)
  - Source KB-ZEEK-CONNSTATE: Zeek conn.log: conn_state values (https://docs.zeek.org/en/master/scripts/base/protocols/conn/main.zeek.html)
  - Source KB-ZEEK-HISTORY: Zeek conn.log: history field (https://docs.zeek.org/en/master/scripts/base/protocols/conn/main.zeek.html)

## Alternative explanations
- Benign traffic with rare connection states (unlikely due to high deviation scores)

## Uncertainty and limitations
- 0.9999 (detector score, not certainty)
- SHAP explains model behavior, not real-world cause

## Recommended response
Monitor for further probes and block REJ connections

## Execution summary
Latency 875.14 s, 6 LLM calls, 5 tool calls, 16823+1147 tokens, peak memory 242.2 MB, stop: final_answer.