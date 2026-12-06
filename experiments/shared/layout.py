"""Explicit filesystem boundary between archived/prototype evidence and final runs."""
from pathlib import Path
from experiments.shared.common import ROOT

FINAL=ROOT/'results/final'
PREVIOUS=ROOT/'results/previous'


def run_root(smoke=False):
    return FINAL/('smoke' if smoke else 'primary')


def validate_final_output(path,smoke=False):
    resolved=Path(path).resolve()
    if not resolved.is_relative_to(run_root(smoke).resolve()):
        raise ValueError('Final collections must live under '+str(run_root(smoke)))
    return resolved
