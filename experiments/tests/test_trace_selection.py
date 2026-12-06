import unittest
from experiments.studies.head_to_head import trace_scopes

class TraceSelectionTests(unittest.TestCase):
    def test_reduced_diagnostics_preserve_primary_scopes(self):
        state=dict(traces=True, scopes=['cross-host','same-host'],
                   trace_blocks=[1], trace_scopes=['cross-host'])
        self.assertEqual(trace_scopes(state,dict(block=1)),['cross-host'])
        self.assertEqual(trace_scopes(state,dict(block=2)),[])
        self.assertEqual(state['scopes'],['cross-host','same-host'])

    def test_default_coverage_and_disabled_traces(self):
        self.assertEqual(trace_scopes(dict(traces=True,scopes=['cross-host','same-host']),dict(block=3)),['cross-host','same-host'])
        self.assertEqual(trace_scopes(dict(traces=False,trace_blocks=[1]),dict(block=1)),[])

class DiagnosticOnlyTests(unittest.TestCase):
    def test_primary_samples_are_excluded_only_for_diagnostics(self):
        from experiments.studies.head_to_head import primary_samples
        self.assertEqual(primary_samples(dict(samples=3, diagnostics_only=True)),0)
        self.assertEqual(primary_samples(dict(samples=3)),3)
