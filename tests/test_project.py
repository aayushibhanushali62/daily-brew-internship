import csv
import os
import sqlite3
from datetime import datetime
import pandas as pd
import tempfile
import unittest

import mine
import support_tool
import sys
from unittest.mock import patch

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from eval.validate import validate
from llm import LLMError, call_llm


class BrewBuddyTests(unittest.TestCase):
    def test_missing_api_key_fails_clearly(self):
        with patch.dict(os.environ, {}, clear=True):
            with self.assertRaises(LLMError) as context:
                call_llm("system", "question")
        self.assertIn("LLM_API_KEY", str(context.exception))
    def test_foundation_has_15_questions_and_structured_kb(self):
        questions, kb_paths, errors = validate()
        self.assertEqual(len(questions), 15)
        self.assertGreaterEqual(len(kb_paths), 15)
        self.assertEqual(errors, [])

    def test_retrieval_returns_relevant_entries(self):
        entries = mine.load_entries()
        selected = mine.retrieve("How should I store opened coffee beans?", entries)
        self.assertTrue(any("storage" in entry["text"] or "airtight" in entry["text"] for entry in selected))

    def test_retrieval_limits_context_to_three_entries(self):
        entries = mine.load_entries()
        selected = mine.retrieve("How much caffeine is in instant coffee?", entries)
        self.assertLessEqual(len(selected), 3)

    def test_retrieval_returns_cold_brew_brewing_entry(self):
        entries = mine.load_entries()
        selected = mine.retrieve("How do I make cold brew at home?", entries)
        selected_text = " ".join(entry["text"] for entry in selected).lower()
        self.assertIn("12–16 hours", selected_text)

    def test_cache_normalizes_near_duplicate_questions(self):
        cache = mine.AnswerCache()
        cache.set("How long does it last?", {"answer": "7 days"})
        self.assertIsNotNone(cache.get("How long does it last"))

    def test_cache_ignores_punctuation_and_case(self):
        cache = mine.AnswerCache()
        cache.set("How much caffeine is in one bottle?", {"answer": "150 mg"})
        self.assertIsNotNone(cache.get("how much caffeine in one bottle"))

    def test_order_status_skip_llm(self):
        fixed = mine.fixed_order_reply("Where is my order DB10231?")
        self.assertIn("order number", fixed)

    def test_hinglish_order_status_skip_llm(self):
        fixed = mine.fixed_order_reply("mera order kidhar hai?")
        self.assertIsNotNone(fixed)
        self.assertIn("AWB", fixed)

    def test_generic_brew_question_is_not_fixed_as_order_status(self):
        fixed = mine.fixed_order_reply("How do I make cold brew at home?")
        self.assertIsNone(fixed)


class SupportToolTests(unittest.TestCase):
    def test_ticket_search_matches_ticket_id_phone_and_message(self):
        tickets = [
            {
                "ticket_id": "T501",
                "customer_phone": "9876500011",
                "message": "where is my order",
                "status": "open",
            },
            {
                "ticket_id": "T502",
                "customer_phone": "9876500033",
                "message": "refund please",
                "status": "closed",
            },
        ]
        self.assertEqual(len(support_tool.filter_tickets(tickets, "T501")), 1)
        self.assertEqual(len(support_tool.filter_tickets(tickets, "refund")), 1)
        self.assertEqual(len(support_tool.filter_tickets(tickets, "9876500011")), 1)
        self.assertEqual(
            len(support_tool.filter_tickets(tickets, related_phones=["9876500033"])),
            1,
        )

    def test_logged_reply_is_persisted_locally(self):
        with tempfile.TemporaryDirectory() as directory:
            db_path = os.path.join(directory, "test.db")
            reply_id = support_tool.log_reply("T501", "I am checking.", db_path)
            connection = sqlite3.connect(db_path)
            try:
                row = connection.execute(
                    "SELECT ticket_id, body FROM reply_log WHERE reply_id = ?",
                    (reply_id,),
                ).fetchone()
            finally:
                connection.close()
        self.assertEqual(row, ("T501", "I am checking."))

    def test_pandas_timestamp_is_supported_by_parse_time(self):
        timestamp = pd.Timestamp("2026-11-20T10:12:00")
        parsed = support_tool.parse_time(timestamp)
        self.assertEqual(parsed, datetime(2026, 11, 20, 10, 12))

    def test_sqlite_indexes_exist(self):
        connection = sqlite3.connect("data/support.db")
        indexes = {
            row[0] for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type='index'"
            )
        }
        connection.close()
        self.assertIn("idx_orders_phone", indexes)
        self.assertIn("idx_orders_order_id", indexes)
        self.assertIn("idx_orders_awb", indexes)

    def test_customer_search_expands_by_phone(self):
        rows = support_tool.search_orders("9876500011")
        self.assertGreater(len(rows), 1)
        self.assertEqual(len({row["customer_phone"] for row in rows}), 1)

    def test_search_by_order_id(self):
        rows = support_tool.search_orders("DB10231")
        self.assertTrue(rows)
        self.assertIn("DB10231", {row["order_id"] for row in rows})

    def test_reply_by_status(self):
        self.assertIn("packed", support_tool.suggested_reply({"status": "packed"}).lower())
        self.assertIn("AWB", support_tool.suggested_reply({
            "status": "shipped", "courier": "Delhivery", "awb": "DL883201",
        }))

    def test_overdue_flag(self):
        self.assertTrue(support_tool.shipped_over_7_days({
            "status": "shipped", "created_at": "2026-11-20T10:12:00",
        }))
        self.assertFalse(support_tool.shipped_over_7_days({
            "status": "delivered", "created_at": "2026-11-20T10:12:00",
        }))


if __name__ == "__main__":
    unittest.main()
