"""Run configuration. Every value here is logged into the trace so runs are reproducible."""
from dataclasses import dataclass, field, asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


@dataclass
class Budget:
    max_tool_calls: int = 10          # hard stop on tool executions per investigation
    max_llm_calls: int = 12           # hard stop on LLM requests per investigation
    max_total_tokens: int = 40000     # prompt + completion tokens summed over all LLM calls (history is resent each turn)
    max_seconds: float = 2400.0       # wall-clock limit per investigation; CPU-only i3 laptop needs ~3-5 min per LLM step
    max_retries_per_tool: int = 1     # retries allowed after a failed call of the same tool


@dataclass
class Config:
    llm_backend: str = "ollama"               # "ollama" or "mock" (mock is for smoke tests only)
    llm_model: str = "qwen3:4b"               # baseline; efficient config uses "qwen3:1.7b"
    ollama_url: str = "http://localhost:11434"
    # Sampling: Qwen3 model card recommends T=0.7, top_p=0.8, top_k=20 for non-thinking mode and warns
    # that greedy decoding (T=0) can cause endless repetition, which Ollama aborts with
    # "token repeat limit reached". The fixed seed keeps runs repeatable.
    temperature: float = 0.7
    top_p: float = 0.8
    top_k: int = 20
    seed: int = 42
    num_ctx: int = 6144                       # longest prompt seen ~3.9k tokens; 8192 needed more RAM
    num_predict: int = 1536                   # cap on tokens per reply, so a reply cannot run forever
    compact_observations: bool = False        # efficiency option: shorter tool outputs to the LLM
    artifacts_dir: Path = ROOT / "artifacts"
    knowledge_file: Path = ROOT / "knowledge" / "passages.jsonl"
    runs_dir: Path = ROOT / "runs"
    required_tools: tuple = ("inspect_traffic", "run_detector", "explain_prediction", "retrieve_knowledge")
    disabled_tools: tuple = ()                # for the tool-failure / evidence-removal diagnostic
    budget: Budget = field(default_factory=Budget)
    measure_energy: bool = True               # CodeCarbon, machine-level, one tracker per investigation
    energy_country_iso: str = "IRL"           # grid carbon intensity for the CO2 figure (energy kWh does not depend on it)
    energy_sample_secs: float = 5.0           # CodeCarbon power sampling interval

    def to_dict(self):
        d = asdict(self)
        for k, v in d.items():
            if isinstance(v, Path):
                d[k] = str(v)
        return d
