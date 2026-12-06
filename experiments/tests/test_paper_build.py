from pathlib import Path
import statistics
import sys
import tempfile
import unittest
from xml.etree import ElementTree as ET
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from experiments.paper.build_paper import cost_per_work
from experiments.paper.paper_document import write_docx


class PaperBuildTests(unittest.TestCase):
    def test_cost_is_computed_per_invocation_then_weighted_equally_per_rebuild(self):
        def row(block,busy,rate):
            return dict(architecture='host-vxlan',profile='optimized',workload='multi',
                        block=block,host_busy_cores=busy,four_gbps=rate)
        # Two observations in boot 1, one in boot 2. Ratios are 1,3,10 CPU s/GB.
        rows=[row(1,1,8),row(1,6,16),row(2,10,8)]
        means=cost_per_work(rows,'host-vxlan','optimized','multi')
        self.assertEqual(means,[2,10])
        self.assertEqual(statistics.mean(means),6)
        self.assertEqual(cost_per_work(rows,'cilium-macvtap','optimized','multi'),[])

    def test_rr_cost_uses_transactions_and_microseconds(self):
        rows=[dict(architecture='a',profile='baseline',workload='rr',block=1,
                   host_busy_cores=2,rr_ops_s=1000)]
        self.assertEqual(cost_per_work(rows,'a','baseline','rr'),[2000])

    def test_word_document_contains_editable_tables_and_correct_header_rows(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/'draft.md';output=root/'draft.docx'
            source.write_text('# Draft\n\n## Results\n\nActual prose.\n\n'
                              '| Condition | Value |\n|---|---:|\n| Native | 8.312 |\n')
            write_docx(source,output)
            with zipfile.ZipFile(output) as archive:
                for name in archive.namelist():
                    if name.endswith(('.xml','.rels')):ET.fromstring(archive.read(name))
                document=ET.fromstring(archive.read('word/document.xml'))
                ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
                self.assertEqual(len(document.findall('.//w:tbl',ns)),1)
                self.assertEqual(len(document.findall('.//w:tr',ns)),2)
                self.assertEqual(len(document.findall('.//w:tblHeader',ns)),1)
                self.assertIn('8.312',archive.read('word/document.xml').decode())


if __name__=='__main__':unittest.main()
