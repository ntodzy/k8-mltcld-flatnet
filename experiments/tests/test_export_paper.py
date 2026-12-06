import copy
import hashlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from experiments.paper import export_paper as export_paper


class PaperExportTests(unittest.TestCase):
    def test_selects_successful_retry_and_retains_original_history(self):
        state = {'plan': [dict(name='control', status='passed', attempts=[
            dict(directory='control-attempt-1', status='failed'),
            dict(directory='control-attempt-2', status='passed')])]}
        before = copy.deepcopy(state)
        selected = export_paper.selected_step(state, 'control')
        self.assertEqual(selected['attempts'][-1]['directory'], 'control-attempt-2')
        self.assertEqual(state, before)
        state['plan'][0]['attempts'][-1]['status'] = 'failed'
        with self.assertRaises(ValueError):
            export_paper.selected_step(state, 'control')

    def test_tuning_profile_is_distinct_from_intrusive_profiling(self):
        for profile, allowed in [('optimized', True), ('baseline', True), (True, False)]:
            state = {'plan': [dict(name='case', status='passed', profile=profile,
                attempts=[dict(directory='case-attempt-1', status='passed')])]}
            if allowed:
                export_paper.selected_step(state, 'case')
            else:
                with self.assertRaises(ValueError):
                    export_paper.selected_step(state, 'case')

    def test_attempt_path_cannot_escape_original_collection(self):
        for path in ('../other', '/tmp/other', 'nested/other', '.'):
            state = {'plan': [dict(name='case', status='passed', attempts=[
                dict(directory=path, status='passed')])]}
            with self.assertRaises(ValueError):
                export_paper.selected_step(state, 'case')

    def test_copies_are_independent_and_record_verified_source_hashes(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            source = root/'source.json'
            source.write_text(json.dumps({'sample': 2, 'value': 42}))
            output = root/'bundle'
            exporter = export_paper.Export(output)
            with patch.object(export_paper, 'ROOT', root):
                exporter.copy(source, output/'copy.json')
            record = exporter.files[0]
            self.assertEqual(record['sha256'], hashlib.sha256(source.read_bytes()).hexdigest())
            self.assertEqual(record['source'], 'source.json')
            self.assertNotEqual(source.stat().st_ino, (output/'copy.json').stat().st_ino)
            (output/'copy.json').write_text('modified copy')
            self.assertEqual(json.loads(source.read_text())['value'], 42)
            link = root/'link'
            link.symlink_to(source)
            with self.assertRaises(ValueError):
                exporter.copy(link, output/'link')


if __name__ == '__main__':
    unittest.main()
