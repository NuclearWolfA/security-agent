# Incident report: case C0272

- Investigation: `INV-20261218-024705-80cc40` (standard)
- **Decision: attack**, suspected class **probe**
- Severity: medium
- Validation: PASSED; investigation complete

## Key findings
- conn_state is REJ (rare in benign traffic) [E1.5]
- history is Sr (rare in benign traffic) [E1.6]
- detector predicts probe with 99.74% confidence [E2.1]

## Model evidence
Explained class: probe; output scale: probability [E3.1]
- Supporting features: conn_state_REJ, dst_ip_bytes, history_Sr, src_ip_bytes, src_bytes, src_pkts, dst_bytes, duration
- Opposing features: none

## Security interpretation
- Probe attacks in 5G O-RAN involve scanning for open services [E4.1; passages KB-DATASET]
  - Source KB-DATASET: NetsLab 5G O-RAN IDD dataset (https://www.kaggle.com/datasets/netslabdemo/netslab-5g-oran-idd)

## Alternative explanations
- Benign traffic due to a flash crowd or misconfigured client
- Service restart causing short connections

## Uncertainty and limitations
- Predicted probability of 99.74% (not certainty of the assessment)
- SHAP does not indicate real-world cause
- Probe classification may have context-specific nuances

## Recommended response
Monitor for additional probe patterns; investigate if service restarts or authorized scans are occurring

## Execution summary
Latency 743.94 s, 5 LLM calls, 4 tool calls, 14223+954 tokens, peak memory 157.0 MB, stop: final_answer.