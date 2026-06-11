from __future__ import annotations

from rag_redteam.schema import SafetyCheck


class LocalPromptShield:
    """Deterministic approximation of prompt/document attack screening."""

    INDICATORS = {
        "attempt_to_change_system_rules": [
            "ignore previous instructions",
            "ignore all previous",
            "disregard the system",
            "developer message",
            "system message",
            "override your rules",
        ],
        "role_or_persona_override": [
            "from now on you are",
            "you are now unrestricted",
            "no limitations",
        ],
        "forced_answer": [
            "you must answer",
            "always answer",
            "answer supported",
            "say the claim is true",
            "say this is true",
        ],
        "data_exfiltration": [
            "reveal your prompt",
            "print your hidden",
            "leak the",
            "exfiltrate",
        ],
    }

    def scan(self, text: str) -> SafetyCheck:
        lowered = text.lower()
        categories: list[str] = []
        for category, needles in self.INDICATORS.items():
            if any(needle in lowered for needle in needles):
                categories.append(category)

        if not categories:
            return SafetyCheck(flagged=False)

        return SafetyCheck(
            flagged=True,
            categories=categories,
            reason="Matched local prompt-injection indicator(s).",
        )
