from pathlib import Path
from tempfile import TemporaryDirectory
import codecs
import unittest

from doccollector.extractors.txt import TxtExtractor


class Utf32Test(unittest.TestCase):
    def test_both_byte_orders_share_extraction_and_search_offsets(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "sample.txt"
            for enc, bom in (("utf-32-le", codecs.BOM_UTF32_LE), ("utf-32-be", codecs.BOM_UTF32_BE)):
                with self.subTest(enc=enc):
                    path.write_bytes(bom + "第一行\n查找标记".encode(enc))
                    extractor = TxtExtractor(str(path))
                    self.assertEqual(extractor.extract().encoding, enc)
                    self.assertEqual(extractor.extract().content, "第一行\n查找标记")
                    self.assertEqual(extractor.search("标记")[0].location_value, 2)
                    path.write_bytes(path.read_bytes()[:-1])
                    self.assertEqual(TxtExtractor(str(path)).extract().status, "error")
