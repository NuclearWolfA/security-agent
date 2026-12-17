# Evidence-based network intrusion investigation agent

A small custom ReAct-style harness (Yao et al., 2023) that runs a local open-weight LLM
(Qwen3 via Ollama, CPU only) and lets it investigate one traffic case with four real tools.
Every call is logged as it happens, every returned item gets an evidence ID, and a validator
checks the final assessment against the trace.

```
            case_id
               |
     +---------v----------+     JSON action      +---------------------------+
     |  LLM (qwen3:4b,    | -------------------> |  Harness                  |
     |  Ollama, local)    | <------------------- |  - tool registry          |
     +--------------------+   OBSERVATION with   |  - budgets (calls/tokens/ |
                              evidence IDs       |    time), retries         |
                                                 |  - rejects final answer   |
                                                 |    until required tools ok|
                                                 +-----+----------+----------+
                 +----------------+-------------+-----+          |
                 v                v             v                v
          inspect_traffic   run_detector  explain_prediction  retrieve_knowledge
          (vs benign train  (your Kaggle  (TreeSHAP on the   (TF-IDF over local
           reference)        model)        detector)          MITRE + papers)
                 \________________\_____________\_______________/
                                   v
             runs/<INV-id>/ trace.jsonl, results/C*.json, evidence.json,
             assessment.json, validation.json, incident_report.md
```

## 1. Export the model from Kaggle (once)

1. Open your Kaggle notebook and add `kaggle_export_cell.py` as the last cell. It is already set up
   for your notebook: it reloads `rf_model.joblib` and `splits.joblib`, uses the TEST split, the
   classes benign/bruteforce/ddos/probe and the 13 numeric + 4 categorical features.
2. Run it and download `artifacts.zip` from the Output panel. Unzip into `security-agent/artifacts/`.
3. `meta.json` records the Kaggle `sklearn_version`. Install exactly that version locally
   (`pip install scikit-learn==<version>`), otherwise the model may not load.

What it writes, and who can read it:

| File | Read by | Contents |
|---|---|---|
| detector.joblib, meta.json | tools | model, class list, feature list, model ID, SHAP output scale |
| benign_reference.json | inspect_traffic | median/p05/p95 per feature from **training benign rows only** |
| cases.csv | tools | test records grouped into cases, neutral IDs `C0001`/`R000001`, **no labels** |
| labels_hidden.csv, test_predictions.csv, eval_cases.txt | evaluate.py only | true class per case, detector predictions, fixed 20+ case subset incl. misclassified and low-score cases |

The toolbox refuses to start if `cases.csv` contains a column that looks like a label.

## 2. Local setup (Windows laptop)

```powershell
python -m venv .venv; .venv\Scripts\activate
pip install -r requirements.txt
# Install Ollama from https://ollama.com/download, then:
ollama pull qwen3:4b      # baseline   (Apache-2.0, ~2.5 GB Q4_K_M)
ollama pull qwen3:1.7b    # efficient  (Apache-2.0)
python build_kb.py        # builds knowledge/passages.jsonl
```

## 3. Run

```powershell
python tests/test_tools.py                             # each tool on its own, no LLM
python run_investigation.py --case-id C0007 --mock     # harness test with a scripted policy, no LLM
python run_investigation.py --list-cases
python run_investigation.py --case-id C0007            # real run with qwen3:4b
python run_investigation.py --rerun runs\INV-...       # reproduce a saved investigation
python run_investigation.py --case-id C0007 --disable-tool explain_prediction   # diagnostic run

python evaluate.py --cases artifacts\eval_cases.txt --tag baseline
python evaluate.py --cases artifacts\eval_cases.txt --tag efficient --model qwen3:1.7b --compact
python evaluate.py --cases artifacts\eval_cases.txt --tag diag_noshap --disable-tool explain_prediction
```

Energy is measured per investigation with CodeCarbon (`agent/energy.py`), see section 4b.
Add `--no-energy` to switch it off. `--mock` is only for testing the plumbing. It is not an LLM and must not appear in reported results.

## 4. Limits and failure behaviour (`agent/config.py`)

| Limit | Default | When reached |
|---|---|---|
| tool calls | 10 | LLM is told to give its final assessment |
| LLM calls | 12 | one forced "final now" turn, then harness fallback = `insufficient_evidence` |
| total tokens | 40 000 | same as above |
| wall time | 900 s | same as above |
| retries per tool | 1 | further calls refused; LLM must note the gap in limitations |

* Unknown tool, bad arguments, unknown record or class: logged as `status=error`, the error is returned as the observation, the LLM may retry.
* Final answer before all four tools succeeded: rejected unless the decision is `insufficient_evidence`.
* Unparseable LLM output: logged with `parsed_ok=false`, the LLM is asked to re-send valid JSON.
* Investigation `status` is `complete` only if each required tool has a successful call.

## 4b. Energy measurement (`agent/energy.py`)

* One CodeCarbon `OfflineEmissionsTracker` per investigation, `tracking_mode="machine"`, sampled every 5 s.
  Machine-level means the separate Ollama process (the LLM) is inside the boundary.
* Logged in the trace `end` event, `assessment.json` and `per_case.csv`: `energy_kwh`, CPU and RAM split,
  `energy_duration_s`, `energy_cpu_mode`, `energy_measurement`, CPU model and TDP. CodeCarbon's raw
  `emissions.csv` is saved in each `runs/<INV-id>/` folder.
* `energy_cpu_mode`: `intel_rapl`/`windows_emi`/`intel_power_gadget` = CPU measured from hardware counters;
  `cpu_load` = TDP x CPU load (modelled); `constant` = fixed share of TDP (modelled). RAM is always modelled.
* `evaluate.py` sums cases for the batch and reports mean/std/min/max per case.
* Outside the boundary: CodeCarbon start-up and the gaps between cases (validation, report rendering),
  screen, Wi-Fi, battery charging losses, Kaggle training and the one-off model download. Inside but not
  ours: any other program running on the laptop, so close other apps and keep the charger state fixed.

## 5. Validation (`agent/validate.py`)

Checks required tool completion, that every cited evidence ID and passage ID resolves to a stored
result, that result files still match their SHA-256 in the trace, and flags numbers in a claim
that do not appear in the evidence that claim cites. The automatic unsupported-claim rate is
(claims without citations + claims with numbers not found in cited evidence) / claims. It is a
lower bound: factual support still needs the manual audit (Part 4.1).

## 6. Things to change before submission

* `knowledge/manual_passages.jsonl` has MITRE entries written as **paraphrases**. Replace each
  `text` with the verbatim description from its URL, set `"verbatim": true`, and add the dataset
  paper and CISA/NIST DDoS guidance PDFs via `knowledge/sources.json`.
* Pick the MITRE techniques that match the attack classes you selected.
* Edit the `kind`/feature wording in `SYSTEM_PROMPT` once you know the real feature names.
