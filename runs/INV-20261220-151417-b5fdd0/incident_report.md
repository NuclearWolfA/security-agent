# Incident report: case C0332

- Investigation: `INV-20261220-151417-b5fdd0` (diagnostic)
- **Decision: attack**, suspected class **bruteforce**
- Severity: medium
- Validation: FAILED or not run; investigation incomplete

## Key findings
- Service is FTP (rare in benign traffic) [E1.4]
- History value 'ShAdDaFf' is rare in benign traffic [E1.5]

## Model evidence
Explained class: bruteforce; output scale: probability [E6.1]
- Supporting features: service=ftp, history=ShAdDaFf
- Opposing features: none

## Security interpretation
- FTP service with unusual history patterns indicates brute-force attempts on 5G O-RAN [E1.4, E1.5; passages KB-DATASET]

## Alternative explanations
- Benign traffic with rare service types (e.g., FTP) due to testing

## Uncertainty and limitations
- Classifier confidence: 0.9993 (high probability)
- Explain prediction tool unavailable
- No direct evidence of actual login attempts

## Recommended response
Block FTP service and monitor for login attempts

## Execution summary
Latency 2804.32 s, 11 LLM calls, 6 tool calls, 42458+3237 tokens, peak memory 200.3 MB, stop: token_budget.