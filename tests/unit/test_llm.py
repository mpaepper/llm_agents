"""Unit tests for the OpenAI 1.x client migration in llm_agents/llm.py.

The module is loaded in isolation via importlib because the package
__init__ imports tool classes that are incompatible with pydantic v2
(pre-existing issue, unrelated to the OpenAI migration; see the skipped
test_project_importable in tests/test_setup_validation.py).
"""
import importlib.util
from pathlib import Path

import pytest


LLM_MODULE_PATH = Path(__file__).parents[2] / "llm_agents" / "llm.py"


def _load_llm_module():
    """Load llm_agents/llm.py as a standalone module, bypassing the package __init__."""
    spec = importlib.util.spec_from_file_location(
        "llm_agents_llm_under_test", LLM_MODULE_PATH
    )
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.unit
class TestChatLLMOpenAIMigration:
    def test_generate_returns_message_content(self, monkeypatch, mock_openai_client):
        """generate() must use the 1.x client API and return choices[0].message.content."""
        # OPENAI_API_KEY is set to "test-key" by the autouse reset_environment fixture
        module = _load_llm_module()
        monkeypatch.setattr(module, "client", mock_openai_client)

        result = module.ChatLLM().generate(prompt="What is 2+2?", stop=None)

        assert result == "Test response"
        mock_openai_client.chat.completions.create.assert_called_once_with(
            model="gpt-5.6-terra",
            messages=[{"role": "user", "content": "What is 2+2?"}],
        )

    def test_generate_sends_temperature_when_set(self, monkeypatch, mock_openai_client):
        module = _load_llm_module()
        monkeypatch.setattr(module, "client", mock_openai_client)

        module.ChatLLM(temperature=0.0).generate(prompt="Hi")

        assert mock_openai_client.chat.completions.create.call_args.kwargs["temperature"] == 0.0

    def test_generate_cuts_text_at_first_stop_pattern(self, monkeypatch, mock_openai_client):
        """The agent relies on this to drop observations the model makes up."""
        module = _load_llm_module()
        monkeypatch.setattr(module, "client", mock_openai_client)
        message = mock_openai_client.chat.completions.create.return_value.choices[0].message
        message.content = "Action Input: 1\n\tObservation: 2\nObservation: 3"

        result = module.ChatLLM().generate(prompt="Hi", stop=["\nObservation:", "\n\tObservation:"])

        assert result == "Action Input: 1"
        assert "stop" not in mock_openai_client.chat.completions.create.call_args.kwargs

    def test_module_builds_client_from_api_key_env(self, monkeypatch):
        """Import-time behavior is preserved: a missing OPENAI_API_KEY raises KeyError."""
        monkeypatch.delenv("OPENAI_API_KEY", raising=False)
        with pytest.raises(KeyError):
            _load_llm_module()