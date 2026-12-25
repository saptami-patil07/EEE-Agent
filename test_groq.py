import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import Mock, patch

import main


class GroqModeTests(unittest.TestCase):
    def test_non_template_question_uses_groq_chat_completions(self):
        question = "Why can a synchronous condenser supply reactive power without a prime mover?"
        response = Mock()
        response.ok = True
        response.json.return_value = {
            "choices": [{"message": {"content": "Mock Groq response."}}]
        }

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            with patch("builtins.input", return_value=question):
                with patch("requests.post", return_value=response) as post:
                    output = io.StringIO()
                    with redirect_stdout(output):
                        main.run_groq_agent()

        post.assert_called_once()
        args, kwargs = post.call_args
        self.assertEqual(args[0], main.GROQ_API_URL)
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer test-key")
        body = kwargs["json"]
        self.assertEqual(body["model"], "llama-3.3-70b-versatile")
        self.assertIn(question, body["messages"][1]["content"])
        self.assertIn("Local formula search results", body["messages"][1]["content"])
        self.assertEqual(body["tools"], [main.GROQ_CALCULATOR_TOOL])
        self.assertIn("Mock Groq response.", output.getvalue())

    def test_calculator_tool_only_evaluates_catalog_formula(self):
        result = main.execute_groq_calculation({
            "subject": "Basic Electrical",
            "formula_title": "Ohm's law",
            "target": "V",
            "known_values": {"I": 2, "R": 10},
        })
        self.assertEqual(result["value"], 20)
        self.assertEqual(result["unit"], "V")
        self.assertEqual(result["verification"], "PASS")

        invalid = main.execute_groq_calculation({
            "subject": "Basic Electrical",
            "formula_title": "arbitrary Python",
            "target": "V",
            "known_values": {"I": 2, "R": 10},
        })
        self.assertIn("error", invalid)

    def test_groq_tool_call_is_calculated_locally_then_returned_to_model(self):
        tool_call = {
            "id": "call-test-1",
            "type": "function",
            "function": {
                "name": "eee_calculator",
                "arguments": json.dumps({
                    "subject": "Basic Electrical",
                    "formula_title": "Ohm's law",
                    "target": "V",
                    "known_values": {"I": 2, "R": 10},
                }),
            },
        }
        first = Mock()
        first.ok = True
        first.json.return_value = {
            "choices": [{
                "message": {"role": "assistant", "content": None, "tool_calls": [tool_call]}
            }]
        }
        second = Mock()
        second.ok = True
        second.json.return_value = {
            "choices": [{"message": {"content": "The voltage is 20 V."}}]
        }

        with patch.dict(os.environ, {"GROQ_API_KEY": "test-key"}):
            with patch("builtins.input", return_value="Find voltage for I=2 A and R=10 ohm"):
                with patch("requests.post", side_effect=[first, second]) as post:
                    output = io.StringIO()
                    with redirect_stdout(output):
                        main.run_groq_agent()

        self.assertEqual(post.call_count, 2)
        second_messages = post.call_args_list[1].kwargs["json"]["messages"]
        tool_message = next(message for message in second_messages if message["role"] == "tool")
        tool_result = json.loads(tool_message["content"])
        self.assertEqual(tool_result["value"], 20)
        self.assertEqual(tool_result["verification"], "PASS")
        self.assertIn("The voltage is 20 V.", output.getvalue())

    def test_missing_key_shows_setup_instructions(self):
        with patch("main.load_groq_api_key", return_value=""):
            with patch("builtins.input", return_value="Explain induction motor slip"):
                output = io.StringIO()
                with redirect_stdout(output):
                    main.run_groq_agent()

        self.assertIn("Groq API key is missing.", output.getvalue())
        self.assertIn("GROQ_API_KEY=your_key", output.getvalue())


if __name__ == "__main__":
    unittest.main()
