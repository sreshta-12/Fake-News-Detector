import os
import json
import logging
import requests
import re
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger(__name__)


class FactChecker:
    def __init__(self, api_base, model, temperature, max_tokens):
        self.api_base = api_base
        self.model = model
        self.temperature = temperature
        self.max_tokens = max_tokens

    def check_claim(self, claim):
        prompt = f"""
You are a fact-checking assistant. Given the claim: "{claim}", respond strictly in valid JSON with no extra text.

Only reply using the following structure:

{{
  "claim": "...",
  "verdict": "True", 
  "evidence": {{
    "Short Explanation": "...",
    "Factual Reasoning": "..."
  }}
}}

The "verdict" must be exactly one of: "True", "False", or "Misleading".
Do not include any extra commentary, explanation, markdown, or text outside the JSON.
"""

        url = f"{self.api_base}/chat/completions"

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": "You are a helpful assistant that verifies factual claims."},
                {"role": "user", "content": prompt}
            ],
            "temperature": self.temperature,
            "max_tokens": self.max_tokens
        }

        headers = {"Content-Type": "application/json"}

        logger.info(f"📡 Sending request to: {url}")
        try:
            response = requests.post(url, headers=headers, json=payload)
            response.raise_for_status()
            result = response.json()
            logger.info(f"🔎 Full API response:\n{json.dumps(result, indent=2)}")
        except Exception as e:
            logger.error(f"❌ Error during API request: {e}")
            return {
                "claim": claim,
                "verdict": "Error",
                "reasoning": str(e),
                "evidence": "No evidence found."
            }

        try:
            if "choices" in result and result["choices"]:
                raw_response = result["choices"][0]["message"]["content"].strip()
            elif "response" in result:
                raw_response = result["response"].strip()
            else:
                raise KeyError("No 'choices' or 'response' found in API result")

            logger.info(f"🧾 Raw LLM response: {raw_response}")
        except Exception as e:
            logger.error(f"❌ Error extracting message content: {e}")
            return {
                "claim": claim,
                "verdict": "Error",
                "reasoning": "Missing valid content in LLM response",
                "evidence": "No evidence found."
            }

        try:
            # Fix common LLM JSON formatting issues: add missing commas
            raw_response = re.sub(
                r'("Short Explanation"\s*:\s*".+?")\s*("Factual Reasoning"\s*:\s*")',
                r'\1,\n\2',
                raw_response,
                flags=re.DOTALL
            )

            decoder = json.JSONDecoder()
            parsed, _ = decoder.raw_decode(raw_response)

            evidence = parsed.get("evidence", {})
            evidence_text = (
                "\n".join(f"{k}: {v}" for k, v in evidence.items())
                if isinstance(evidence, dict)
                else str(evidence)
            )

            return {
                "claim": parsed.get("claim", claim),
                "verdict": parsed.get("verdict", "Unknown"),
                "reasoning": evidence_text or "No reasoning provided.",
                "evidence": evidence_text or "No evidence found."
            }

        except Exception as e:
            logger.error(f" Error parsing LLM JSON response: {e}")
            return {
                "claim": claim,
                "verdict": "Error",
                "reasoning": "No valid JSON object found in response",
                "evidence": "No evidence found."
            } 