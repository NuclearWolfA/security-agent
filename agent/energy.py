"""Per-investigation energy measurement with CodeCarbon.

Tracking mode is "machine": CodeCarbon reads whole-machine CPU and RAM power, so the separate
Ollama process (where the LLM actually runs) is inside the measurement boundary, but so is
everything else running on the laptop at the time (browser, OS background tasks).

Whether the CPU figure is measured or modelled depends on what CodeCarbon finds:
  intel_rapl / windows_emi / intel_power_gadget  -> CPU power read from hardware counters (measured)
  cpu_load                                       -> CPU TDP x current CPU load (modelled)
  constant                                       -> fixed fraction of TDP (modelled, crudest fallback)
RAM energy is always modelled by CodeCarbon (power per GB of installed RAM). No GPU is used.

If codecarbon is not installed or fails, the run continues and energy fields are None.
"""
import logging

MEASURED_MODES = {"intel_rapl", "windows_emi", "intel_power_gadget"}


class EnergyMeter:
    def __init__(self, cfg, project_name="investigation", output_dir=None):
        self.cfg, self.project_name, self.output_dir = cfg, project_name, output_dir
        self.tracker, self.error = None, None

    def start(self):
        if not getattr(self.cfg, "measure_energy", True):
            self.error = "disabled"
            return self
        try:
            from codecarbon import OfflineEmissionsTracker
            logging.getLogger("codecarbon").setLevel(logging.ERROR)
            self.tracker = OfflineEmissionsTracker(
                country_iso_code=self.cfg.energy_country_iso, project_name=self.project_name,
                tracking_mode="machine", measure_power_secs=self.cfg.energy_sample_secs,
                log_level="error", output_dir=str(self.output_dir or self.cfg.runs_dir))  # writes emissions.csv
            self.tracker.start()
        except Exception as e:  # never let energy logging break an investigation
            self.tracker, self.error = None, f"{type(e).__name__}: {e}"
        return self

    def stop(self) -> dict:
        out = {"energy_kwh": None, "cpu_energy_kwh": None, "ram_energy_kwh": None,
               "energy_duration_s": None, "energy_cpu_mode": None, "energy_measurement": "not measured",
               "energy_cpu_tdp_w": None, "energy_cpu_model": None, "energy_tracking_mode": None,
               "energy_error": self.error}
        if self.tracker is None:
            return out
        try:
            self.tracker.stop()
            d = self.tracker.final_emissions_data
            cpu = next((h for h in getattr(self.tracker, "_hardware", []) if type(h).__name__ == "CPU"), None)
            mode = getattr(cpu, "_mode", None)
            out.update({
                "energy_kwh": d.energy_consumed, "cpu_energy_kwh": d.cpu_energy, "ram_energy_kwh": d.ram_energy,
                "energy_duration_s": round(d.duration, 2), "energy_cpu_mode": mode,
                "energy_measurement": ("measured CPU, modelled RAM" if mode in MEASURED_MODES
                                       else f"modelled (CPU {mode}, TDP-based; RAM modelled)"),
                "energy_cpu_tdp_w": getattr(cpu, "_tdp", None), "energy_cpu_model": d.cpu_model,
                "energy_tracking_mode": d.tracking_mode, "energy_codecarbon_version": d.codecarbon_version,
                "energy_cpu_count": d.cpu_count, "energy_ram_total_gb": round(d.ram_total_size, 1), "energy_os": d.os,
            })
        except Exception as e:
            out["energy_error"] = f"{type(e).__name__}: {e}"
        return out
