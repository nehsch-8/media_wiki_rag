#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
test_llm_local_ollama.py

Unit tests for llm_local_ollama.py.
"""

import unittest
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

from src.llm_local_ollama import (
    OllamaChatClient,
    build_rag_prompt,
    download_model_if_needed,
    print_ollama_stream,
    rag_system_message,
)


# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------
def _make_stream_chunk(content: str = "", thinking: str = ""):
    """Build a mock Ollama stream chunk."""
    return SimpleNamespace(
        message=SimpleNamespace(
            content=content,
            thinking=thinking,
        )
    )


# ---------------------------------------------------------------------------
# TESTS
# ---------------------------------------------------------------------------
class TestBuildRagPrompt(unittest.TestCase):
    """Tests for RAG prompt assembly."""

    def test_build_rag_prompt_includes_all_sections(self):
        """Prompt should contain context, sources, and the user query."""
        query = "What is chunking?"
        context = "[1] Test Page\nSome wiki content."
        sources = "[1] http://example.com/page"

        prompt = build_rag_prompt(query, context, sources)

        self.assertIn("CONTEXT:", prompt)
        self.assertIn(context, prompt)
        self.assertIn("SOURCES:", prompt)
        self.assertIn(sources, prompt)
        self.assertIn("USER QUERY:", prompt)
        self.assertIn(query, prompt)


class TestDownloadModelIfNeeded(unittest.TestCase):
    """Tests for model download helper."""

    @patch("src.llm_local_ollama.ollama.pull")
    @patch("src.llm_local_ollama.ollama.delete")
    @patch("src.llm_local_ollama.ollama.list")
    def test_returns_false_when_model_already_present(
        self,
        mock_list,
        mock_delete,
        mock_pull,
    ):
        """No download should happen when the model is already installed."""
        mock_list.return_value = SimpleNamespace(
            models=[SimpleNamespace(model="gemma2:2b")]
        )

        result = download_model_if_needed("gemma2:2b")

        self.assertFalse(result)
        mock_pull.assert_not_called()
        mock_delete.assert_not_called()

    @patch("src.llm_local_ollama.ollama.pull")
    @patch("src.llm_local_ollama.ollama.delete")
    @patch("src.llm_local_ollama.ollama.list")
    def test_pulls_model_when_missing(
        self,
        mock_list,
        mock_delete,
        mock_pull,
    ):
        """Missing models should trigger a pull."""
        mock_list.return_value = SimpleNamespace(
            models=[SimpleNamespace(model="old-model")]
        )

        result = download_model_if_needed("gemma2:2b")

        self.assertTrue(result)
        mock_pull.assert_called_once_with("gemma2:2b")
        mock_delete.assert_called_once_with("old-model")


class TestPrintOllamaStream(unittest.TestCase):
    """Tests for streamed response handling."""

    @patch("builtins.print")
    def test_accumulates_content_from_stream(self, mock_print):
        """Stream handler should return the full generated answer."""
        stream = [
            _make_stream_chunk(content="Hello "),
            _make_stream_chunk(content="world."),
        ]

        result = print_ollama_stream(stream, start_time=0.0)

        self.assertEqual(result, "Hello world.")

    @patch("builtins.print")
    def test_skips_thinking_and_returns_content(self, mock_print):
        """Thinking tokens should be printed but not included in the return value."""
        stream = [
            _make_stream_chunk(thinking="Let me think"),
            _make_stream_chunk(content="Final answer."),
        ]

        result = print_ollama_stream(stream, start_time=0.0)

        self.assertEqual(result, "Final answer.")


class TestOllamaChatClient(unittest.TestCase):
    """Tests for the Ollama chat client wrapper."""

    def setUp(self):
        """Create a client without contacting Ollama."""
        patcher = patch(
            "src.llm_local_ollama.download_model_if_needed",
            return_value=False,
        )
        self.addCleanup(patcher.stop)
        patcher.start()

        self.client = OllamaChatClient("test-model")

    def test_init_sets_model_and_system_message(self):
        """Client should store the model name and default system prompt."""
        self.assertEqual(self.client.model, "test-model")
        self.assertEqual(self.client.system_message, rag_system_message)
        self.assertEqual(self.client.message_history, [])

    def test_add_message_appends_to_history(self):
        """Messages should be stored in conversation history."""
        self.client.add_message("user", "First question")
        self.client.add_message("assistant", "First answer")

        self.assertEqual(len(self.client.message_history), 2)
        self.assertEqual(self.client.message_history[0]["role"], "user")
        self.assertEqual(self.client.message_history[1]["content"], "First answer")

    def test_add_message_trims_history_when_it_grows_too_large(self):
        """History should be trimmed once it exceeds the configured limit."""
        for index in range(8):
            self.client.add_message("user", f"message-{index}")

        self.assertEqual(len(self.client.message_history), 7)
        self.assertEqual(self.client.message_history[0]["content"], "message-1")
        self.assertEqual(self.client.message_history[-1]["content"], "message-7")

    @patch("src.llm_local_ollama.ollama.chat")
    def test_regular_chat_builds_expected_messages(self, mock_chat):
        """Regular chat should send system prompt, history, and user prompt."""
        mock_chat.return_value = SimpleNamespace(
            message=SimpleNamespace(content="Answer."),
            model="test-model",
            prompt_eval_count=10,
            eval_count=5,
            total_duration=1_000_000_000,
        )
        self.client.add_message("user", "Earlier question")
        self.client.add_message("assistant", "Earlier answer")

        self.client.regular_chat("New question")

        mock_chat.assert_called_once()
        _, kwargs = mock_chat.call_args
        messages = kwargs["messages"]

        self.assertEqual(messages[0], rag_system_message)
        self.assertEqual(messages[1]["content"], "Earlier question")
        self.assertEqual(messages[2]["content"], "Earlier answer")
        self.assertEqual(messages[3]["role"], "user")
        self.assertEqual(messages[3]["content"], "New question")
        self.assertFalse(kwargs["stream"])
        self.assertEqual(kwargs["options"]["num_predict"], 220)

    @patch("src.llm_local_ollama.ollama.chat")
    def test_stream_chat_enables_streaming(self, mock_chat):
        """Stream chat should call Ollama with stream=True."""
        mock_chat.return_value = iter([])

        result = self.client.stream_chat("Streamed question")

        mock_chat.assert_called_once()
        _, kwargs = mock_chat.call_args
        self.assertTrue(kwargs["stream"])
        self.assertEqual(kwargs["messages"][-1]["content"], "Streamed question")
        self.assertEqual(result, mock_chat.return_value)


if __name__ == "__main__":
    unittest.main()
