import json
from types import SimpleNamespace

import pytest

from app.services import tailoring_service


class FakeCompletions:
    def __init__(self, response_text: str):
        self._response_text = response_text
        self.last_call_kwargs = None

    def create(self, **kwargs):
        self.last_call_kwargs = kwargs
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=self._response_text))]
        )


class FakeOpenAIClient:
    def __init__(self, api_key: str, base_url: str, response_text: str = ""):
        self.api_key = api_key
        self.base_url = base_url
        self.chat = SimpleNamespace(completions=FakeCompletions(response_text))


@pytest.fixture
def base_resume():
    return "Cloud Infrastructure Engineer skilled in Terraform, Kubernetes, and Azure IAM/SSO."


def _mock_openai_compatible_client(monkeypatch, response_text: str):
    monkeypatch.setattr(tailoring_service.settings, "LLM_PROVIDER", "anthropic")

    def _factory(api_key, base_url):
        return FakeOpenAIClient(api_key, base_url, response_text)

    monkeypatch.setattr(tailoring_service, "OpenAI", _factory)


def test_tailor_resume_parses_valid_json_response(monkeypatch, base_resume):
    monkeypatch.setattr(tailoring_service.settings, "ANTHROPIC_API_KEY", "test-key")
    payload = {
        "summary": "Platform engineer focused on Terraform and Kubernetes.",
        "tailored_resume_text": base_resume,
        "skills_order": ["terraform", "kubernetes", "azure"],
        "reasoning": "Prioritized IaC and container orchestration to match the JD.",
    }
    _mock_openai_compatible_client(monkeypatch, json.dumps(payload))

    result = tailoring_service.tailor_resume(
        base_resume_text=base_resume,
        job_title="Platform Engineer",
        company="Acme",
        job_description="Looking for Terraform and Kubernetes expertise.",
    )

    assert result.summary == payload["summary"]
    assert result.tailored_resume_text == base_resume
    assert result.skills_order == ["terraform", "kubernetes", "azure"]


def test_tailor_resume_strips_markdown_fences(monkeypatch, base_resume):
    monkeypatch.setattr(tailoring_service.settings, "ANTHROPIC_API_KEY", "test-key")
    payload = {
        "summary": "Summary text",
        "tailored_resume_text": base_resume,
        "skills_order": ["terraform"],
        "reasoning": "reasoning",
    }
    fenced = f"```json\n{json.dumps(payload)}\n```"
    _mock_openai_compatible_client(monkeypatch, fenced)

    result = tailoring_service.tailor_resume(
        base_resume_text=base_resume,
        job_title="Platform Engineer",
        company="Acme",
        job_description="JD text",
    )

    assert result.summary == "Summary text"


def test_tailor_resume_uses_fallback_without_api_key(monkeypatch, base_resume):
    monkeypatch.setattr(tailoring_service.settings, "ANTHROPIC_API_KEY", "")
    monkeypatch.setattr(tailoring_service.settings, "LLM_PROVIDER", "anthropic")

    result = tailoring_service.tailor_resume(
        base_resume_text=base_resume,
        job_title="Platform Engineer",
        company="Acme",
        job_description="JD text",
    )

    assert result.ai_version == "fallback-v1"
    assert base_resume in result.tailored_resume_text
