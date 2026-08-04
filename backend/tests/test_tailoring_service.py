import json
import types

import pytest

from app.services import tailoring_service


class FakeTextBlock:
    def __init__(self, text: str):
        self.type = "text"
        self.text = text


class FakeResponse:
    def __init__(self, content):
        self.content = content


class FakeMessages:
    def __init__(self, response_text: str):
        self._response_text = response_text
        self.last_call_kwargs = None

    def create(self, **kwargs):
        self.last_call_kwargs = kwargs
        return FakeResponse([FakeTextBlock(self._response_text)])


class FakeAnthropicClient:
    def __init__(self, api_key: str, response_text: str = ""):
        self.messages = FakeMessages(response_text)


@pytest.fixture
def base_resume():
    return "Cloud Infrastructure Engineer skilled in Terraform, Kubernetes, and Azure IAM/SSO."


def _mock_anthropic(monkeypatch, response_text: str):
    def _factory(api_key):
        return FakeAnthropicClient(api_key, response_text)

    monkeypatch.setattr(tailoring_service, "Anthropic", _factory)


def test_tailor_resume_parses_valid_json_response(monkeypatch, base_resume):
    monkeypatch.setattr(tailoring_service.settings, "ANTHROPIC_API_KEY", "test-key")
    payload = {
        "summary": "Platform engineer focused on Terraform and Kubernetes.",
        "tailored_resume_text": base_resume,
        "skills_order": ["terraform", "kubernetes", "azure"],
        "reasoning": "Prioritized IaC and container orchestration to match the JD.",
    }
    _mock_anthropic(monkeypatch, json.dumps(payload))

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
    _mock_anthropic(monkeypatch, fenced)

    result = tailoring_service.tailor_resume(
        base_resume_text=base_resume,
        job_title="Platform Engineer",
        company="Acme",
        job_description="JD text",
    )

    assert result.summary == "Summary text"


def test_tailor_resume_raises_without_api_key(monkeypatch, base_resume):
    monkeypatch.setattr(tailoring_service.settings, "ANTHROPIC_API_KEY", "")

    with pytest.raises(RuntimeError):
        tailoring_service.tailor_resume(
            base_resume_text=base_resume,
            job_title="Platform Engineer",
            company="Acme",
            job_description="JD text",
        )
