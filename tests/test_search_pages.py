import unittest

from doccollector.extractors.base import ContentUnit, HitLocation
from doccollector.index.database import IndexDatabase
from doccollector.search.engine import SearchEngine, format_location


class SearchPageTests(unittest.TestCase):
    def setUp(self):
        self.db = IndexDatabase(":memory:")
        self.addCleanup(self.db.close)
        self.search = SearchEngine(self.db)
        for folder in ("z", "A", "b"):
            text = f"{folder} Test_100% 正文"
            self.db.upsert_document(f"{folder}/copy.txt", "copy.txt", ".txt", 50, 100.0,
                                    content=text, units=[ContentUnit(text, "line", 1)])

    def test_paging_breaks_ties_by_path_and_preserves_totals(self):
        for sort_key in ("name", "size", "modified"):
            with self.subTest(order=sort_key):
                page = self.search.search("Test", order_by=sort_key, limit=1, offset=1)
                self.assertEqual([item.path for item in page.results], ["b/copy.txt"])
                rest = self.search.search("Test", order_by=sort_key, offset=1)
                self.assertEqual([item.path for item in rest.results], ["b/copy.txt", "z/copy.txt"])
                self.assertEqual((rest.total_files, rest.total_size), (3, 150))
                self.assertEqual(self.search.search("Test", limit=0).results, [])
        for options in ({"limit": -1}, {"offset": 2**63}, {"offset": True}):
            with self.assertRaises(ValueError):
                self.search.search(**options)

    def test_pasted_literal_query_locates_the_same_text_as_the_index(self):
        query = "  test_100%\n"
        results = self.search.search(query)
        self.assertEqual(results.total_files, 3)
        for result in results.results:
            hit, = self.search.locate(result.path, query, result.content_version)
            self.assertEqual((hit.matched_text, hit.column), ("Test_100%", 3))
            self.assertEqual(self.search.locate(result.path, "   "), [])

    def test_preview_disambiguates_identical_words_and_preserves_spacing(self):
        text = "🌱 one test two TEST 三"
        self.db.upsert_document("words.txt", "words.txt", ".txt", 50, 100.0,
                                content=text, units=[ContentUnit(text, "line", 7)])
        hits = self.search.locate("words.txt", "test")
        self.assertEqual([format_location(h) for h in hits], ["行7 列7", "行7 列16"])
        for hit in hits:
            self.assertEqual(hit.context_before + hit.matched_text + hit.context_after, text)
        self.assertEqual(format_location(HitLocation("line", 7)), "行7")
        self.assertEqual(format_location(HitLocation("page", 9)), "页9")

    def test_page_preview_flattens_line_breaks_without_joining_words(self):
        text = "before\r\nmatch\u2028after"
        self.db.upsert_document("words.pdf", "words.pdf", ".pdf", 50, 100.0,
                                content=text, units=[ContentUnit(text, "page", 3)])
        hit, = self.search.locate("words.pdf", "match")
        self.assertEqual(format_location(hit), "页3")
        self.assertEqual((hit.context_before, hit.context_after), ("before ", " after"))
