import unittest

from doccollector.extractors.base import ContentUnit
from doccollector.index.database import IndexDatabase
from doccollector.search.engine import SearchEngine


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
