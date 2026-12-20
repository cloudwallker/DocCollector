import unittest
from types import SimpleNamespace
from unittest.mock import Mock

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

    def test_table_reads_one_hit_but_preview_keeps_all_positions(self):
        text = "test Test TEST"
        self.db.upsert_document("dense.txt", "dense.txt", ".txt", 14, 100.0,
                                content=text, units=[ContentUnit(text, "line", 1)])
        locate = self.search.locate
        self.assertEqual([hit.column for hit in locate("dense.txt", "test", limit=1)], [1])
        self.assertEqual([hit.column for hit in locate("dense.txt", "test")], [1, 6, 11])
        for invalid in (0, -1, True):
            with self.assertRaises(ValueError):
                locate("dense.txt", "test", limit=invalid)

    def test_path_exclusion_is_literal_and_precedes_paging(self):
        from doccollector.search.engine import SearchFilters

        self.db.upsert_document("a_%/copy.txt", "copy.txt", ".txt", 100, 100.0, content="Test")
        filters = SearchFilters(path_contains="copy", path_excludes="_%")
        result = self.search.search("Test", filters=filters, limit=1, offset=1)
        self.assertEqual([item.path for item in result.results], ["b/copy.txt"])
        self.assertEqual((result.total_files, result.total_size), (3, 150))
        self.assertEqual(self.search.search(filters=SearchFilters(path_excludes="COPY")).total_files, 0)
        self.assertEqual(self.search.search().total_files, 4)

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


class QueueTests(unittest.TestCase):
    def test_table_and_preview_requests_can_finish_in_either_order(self):
        from doccollector.ui.main_window import MainWindow

        result = SimpleNamespace(path="demo", content_version="v1", modified=0)
        for order in ((True, False), (False, True)):
            ui = SimpleNamespace(_search_seq=1, _focus_seq=4, _location_pending={},
                                 _location_worker=Mock(), model=Mock(), preview=Mock())
            ui.preview._path = result.path
            for focus in [0, 3, 4]:
                MainWindow._queue_location(ui, result, "word", focus)
            self.assertEqual(ui._location_worker.submit.call_count, 2)
            for full in order:
                hits = [1, 2, 3] if full else [1]
                MainWindow._on_location_ready(ui, 1, "demo", "v1", "word", hits, False, "", full)
            ui.preview.show_file.assert_called_once_with("demo", "word", [1, 2, 3])
            self.assertFalse(ui._location_pending)
