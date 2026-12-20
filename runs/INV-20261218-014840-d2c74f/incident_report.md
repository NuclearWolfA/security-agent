# Incident report: case C0189

- Investigation: `INV-20261218-014840-d2c74f` (standard)
- **Decision: attack**, suspected class **ddos**
- Severity: high
- Validation: PASSED; investigation complete

## Key findings
- The connection state RSTO (0.011 benign share) and history SHR (0.004 benign share) are rare in benign traffic [E1.5, E1.6]
- The model attributes 99% probability to DDoS using features like src_pkts (6.0), src_bytes (0.0), and dst_ip_bytes (88.0) [E3.1]

## Model evidence
Explained class: ddos; output scale: probability [E3.1]
- Supporting features: src_pkts, src_bytes, conn_state_RSTO, dst_ip_bytes, dst_bytes, conn_state_SF, history_ShR
- Opposing features: none

## Security interpretation
- RSTO and SHR indicate connections that were established but aborted (RST) or half-open, typical of DDoS scans in 5G O-RAN [E4.2; passages KB-ZEEK-CONNSTATE]
  - Source KB-ZEEK-CONNSTATE: Zeek conn.log: conn_state values (https://docs.zeek.org/en/master/scripts/base/protocols/conn/main.zeek.html)

## Alternative explanations
- Benign traffic with rare connection states (unlikely, as benign share is very low)

## Uncertainty and limitations
- Model score 0.99 (high confidence, but not absolute certainty)
- SHAP shows model behavior, not real-world cause; actual attack type may differ

## Recommended response
Block traffic from source IP with RSTO state to mitigate DDoS

## Execution summary
Latency 929.6 s, 5 LLM calls, 4 tool calls, 14372+1256 tokens, peak memory 178.3 MB, stop: final_answer.