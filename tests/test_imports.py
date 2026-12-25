import importlib

MODULES = ["stealth_emonitor", "stealth_emonitor.cli", "stealth_emonitor.threat_model",
           "stealth_emonitor.envs", "stealth_emonitor.envs.gym_env", "stealth_emonitor.methods",
           "stealth_emonitor.attacks", "stealth_emonitor.baselines", "stealth_emonitor.metrics",
           "stealth_emonitor.theory.bounds", "stealth_emonitor.theory.checks",
           "stealth_emonitor.simulation", "stealth_emonitor.experiments.runner",
           "stealth_emonitor.experiments.export_paper_data", "stealth_emonitor.experiments.aggregate",
           "stealth_emonitor.experiments.plot_previews", "stealth_emonitor.experiments.run_ablation",
           "stealth_emonitor.experiments.run_sensitivity", "stealth_emonitor.utils.provenance"]


def test_all_modules_import():
    for m in MODULES:
        importlib.import_module(m)
