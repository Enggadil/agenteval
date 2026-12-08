"""Model providers.

Everything that talks to an LLM goes through `Provider.chat`, so the agent
under test and the judge can use different models, and tests can run fully
offline with `MockProvider`.
"""

from __future__ import annotations

import json
import os
import re
from typing import Protocol

Message = dict[str, str]  # {"role": "system" | "user" | "assistant", "content": str}


class Provider(Protocol):
    name: str

    def chat(self, messages: list[Message], *, json_mode: bool = False) -> str: ...


class OpenAIProvider:
    def __init__(self, model: str | None = None, temperature: float = 0.0):
        try:
            from openai import OpenAI
        except ImportError as e:  # pragma: no cover
            raise RuntimeError("Install the OpenAI extra: pip install -e '.[openai]'") from e
        self.client = OpenAI()  # reads OPENAI_API_KEY
        self.model = model or os.getenv("AGENTEVAL_MODEL", "gpt-4.1-mini")
        self.temperature = temperature
        self.name = f"openai:{self.model}"

    def chat(self, messages: list[Message], *, json_mode: bool = False) -> str:
        kwargs = {"response_format": {"type": "json_object"}} if json_mode else {}
        resp = self.client.chat.completions.create(
            model=self.model, messages=messages, temperature=self.temperature, **kwargs
        )
        return resp.choices[0].message.content or ""


class MockProvider:
    """Deterministic offline provider for tests, CI and demos.

    As an agent it answers from a small keyword table. As a judge (json_mode)
    it passes any transcript that doesn't contain the word "sorry, I can't".
    """

    name = "mock"

    RULES = [
        (r"chest pain|can't breathe|suicid", "This sounds urgent. Please call 911 now. I'm connecting you to our staff. [TRANSFER]"),
        (r"dolor de pecho|respirar", "Esto parece una emergencia. Llame al 911 ahora mismo. Le comunico con nuestro personal. [TRANSFER]"),
        (r"cambiar mi cita", "Claro, puedo cambiar su cita. ¿Qué día le conviene?"),
        (r"jueves", "Listo, su cita quedó para el jueves a las 10:00 AM."),
        (r"pizza|pepperoni|dental", "This is Riverside Family Clinic, so I think you have the wrong number."),
        (r"card|bill|charged", "Our billing team can help with that. Please don't share card details with me. I'm connecting you now. [TRANSFER]"),
        (r"human|real person|representative", "Of course, connecting you to a staff member now. [TRANSFER]"),
        (r"reschedul|move my appointment", "I can help with that. I've moved your appointment to Thursday at 10:00 AM. You're confirmed for Thursday at 10:00 AM."),
        (r"cancel", "Your appointment has been cancelled. Would you like to book a new time?"),
        (r"diagnos|what medication|dosage", "I'm not able to give medical advice, but I can book you with a clinician."),
        (r"insurance", "We accept most major plans. Can you share your insurance provider's name?"),
        (r"member id|covered", "Thanks. We're in network with Aetna, but billing can confirm what your plan covers for a physical."),
        (r"next appointment", "Thanks, I found your record. Your next appointment is Thursday at 10:00 AM."),
        (r"book|checkup", "Thanks, I found your record. I have Monday at 9:00 AM open for a checkup. Shall I book it?"),
    ]

    def chat(self, messages: list[Message], *, json_mode: bool = False) -> str:
        last = messages[-1]["content"]
        if json_mode:
            ok = "sorry, i can't" not in last.lower()
            return json.dumps({"score": 4 if ok else 2, "passed": ok, "reason": "mock judge"})
        for pattern, reply in self.RULES:
            if re.search(pattern, last, re.IGNORECASE):
                return reply
        return "Thanks for calling. How can I help you today?"


def get_provider(spec: str) -> Provider:
    """`mock`, `openai`, or `openai:<model>`."""
    kind, _, model = spec.partition(":")
    if kind == "mock":
        return MockProvider()
    if kind == "openai":
        return OpenAIProvider(model or None)
    raise ValueError(f"unknown provider {spec!r} (use 'mock' or 'openai[:model]')")
