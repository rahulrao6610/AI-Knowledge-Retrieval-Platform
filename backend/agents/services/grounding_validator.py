
import json
import re
import unicodedata


class GroundingValidator:

    MIN_QUOTE_LENGTH = 12

    MAX_QUOTE_LENGTH = 1500

    MAX_EVIDENCE_ITEMS = 10

    INSUFFICIENT_INFORMATION = (
        "The uploaded documents do not provide enough "
        "verified information to answer this question fully."
    )

    # -------------------------------------------------
    # 1. Normalize document text
    # -------------------------------------------------

    def normalize_text(self, text):

        if not isinstance(text, str):
            return ""

        text = unicodedata.normalize(
            "NFKC",
            text
        )

        text = text.translate(
            str.maketrans({
                "\u2010": "-",
                "\u2011": "-",
                "\u2013": "-",
                "\u2014": "-",
                "\u2018": "'",
                "\u2019": "'",
                "\u201c": '"',
                "\u201d": '"'
            })
        )

        return " ".join(text.split())

    # -------------------------------------------------
    # 2. Parse structured LLM output
    # -------------------------------------------------

    def parse_output(self, raw_output):

        if isinstance(raw_output, dict):
            return raw_output

        if not isinstance(raw_output, str):
            return None

        raw_output = raw_output.strip()

        # Remove optional Markdown JSON code fences.

        raw_output = re.sub(
            r"^```(?:json)?\s*",
            "",
            raw_output,
            flags=re.IGNORECASE
        )

        raw_output = re.sub(
            r"\s*```$",
            "",
            raw_output
        )

        try:

            parsed = json.loads(raw_output)

            if not isinstance(parsed, dict):
                return None

            return parsed

        except (json.JSONDecodeError, TypeError):

            return None

    # -------------------------------------------------
    # 3. Verify a quotation against its source
    # -------------------------------------------------

    def verify_quote(self, quote, source_content):

        if not isinstance(quote, str):
            return False

        if not isinstance(source_content, str):
            return False

        normalized_quote = self.normalize_text(
            quote
        )

        normalized_source = self.normalize_text(
            source_content
        )

        if len(normalized_quote) < self.MIN_QUOTE_LENGTH:
            return False

        if len(normalized_quote) > self.MAX_QUOTE_LENGTH:
            return False

        if not normalized_source:
            return False

        return normalized_quote in normalized_source

    # -------------------------------------------------
    # 4. Validate supporting evidence
    # -------------------------------------------------

    def validate_evidence(
        self,
        evidence_items,
        source_passages
    ):

        verified = []

        rejected = []

        seen = set()

        if not isinstance(evidence_items, list):

            return {
                "verified": [],
                "rejected": [
                    {"reason": "invalid_evidence_format"}
                ]
            }

        for item in evidence_items[
            :self.MAX_EVIDENCE_ITEMS
        ]:

            if not isinstance(item, dict):

                rejected.append({
                    "reason": "invalid_evidence_item"
                })

                continue

            source_number = item.get("source")

            quote = item.get("quote")

            # Validate the source number.

            if (
                isinstance(source_number, bool)
                or not isinstance(source_number, int)
                or not 1 <= source_number <= len(
                    source_passages
                )
            ):

                rejected.append({
                    "reason": "invalid_source_number"
                })

                continue

            source_content = source_passages[
                source_number - 1
            ]

            # Verify the quotation.

            if not self.verify_quote(
                quote,
                source_content
            ):

                rejected.append({
                    "source": source_number,
                    "reason": "quotation_not_verified"
                })

                continue

            normalized_quote = self.normalize_text(
                quote
            )

            key = (
                source_number,
                normalized_quote
            )

            if key in seen:
                continue

            seen.add(key)

            verified.append({
                "source": source_number,
                "quote": normalized_quote
            })

        return {
            "verified": verified,
            "rejected": rejected
        }

    # -------------------------------------------------
    # 5. Build a strictly extractive answer
    # -------------------------------------------------

    def build_extractive_answer(
        self,
        verified_evidence,
        sufficient_information=False
    ):

        if not verified_evidence:

            return self.INSUFFICIENT_INFORMATION

        answer_parts = [
            "Relevant excerpts from the uploaded documents:"
        ]

        for index, item in enumerate(
            verified_evidence,
            start=1
        ):

            source_number = item["source"]

            quote = item["quote"]

            answer_parts.append(
                f'{index}. "{quote}" '
                f"[Source {source_number}]"
            )

        if not sufficient_information:

            answer_parts.append(
                self.INSUFFICIENT_INFORMATION
            )

        return "\n\n".join(answer_parts)

    # -------------------------------------------------
    # 6. Main grounding validation method
    # -------------------------------------------------

    def validate(
        self,
        raw_output,
        source_passages
    ):

        diagnostics = {
            "grounding_status": "unverified",
            "output_format_valid": False,
            "available_sources": 0,
            "verified_evidence_count": 0,
            "rejected_evidence_count": 0,
            "fallback_used": False,
            "model_reports_sufficient": False,
            "semantic_support_verified": False,
            "response_mode": "extractive"
        }

        if (
            not isinstance(source_passages, list)
            or not source_passages
        ):

            diagnostics["grounding_status"] = (
                "no_evidence"
            )

            diagnostics["fallback_used"] = True

            return {
                "answer": self.INSUFFICIENT_INFORMATION,
                "verified_evidence": [],
                "diagnostics": diagnostics
            }

        diagnostics["available_sources"] = len(
            source_passages
        )

        parsed = self.parse_output(raw_output)

        if parsed is None:

            diagnostics["grounding_status"] = (
                "invalid_output"
            )

            diagnostics["fallback_used"] = True

            return {
                "answer": self.INSUFFICIENT_INFORMATION,
                "verified_evidence": [],
                "diagnostics": diagnostics
            }

        diagnostics["output_format_valid"] = True

        sufficient_information = (
            parsed.get("sufficient_information")
            is True
        )

        diagnostics["model_reports_sufficient"] = (
            sufficient_information
        )

        evidence_result = self.validate_evidence(

            evidence_items=parsed.get(
                "evidence", []
            ),

            source_passages=source_passages

        )

        verified = evidence_result["verified"]

        rejected = evidence_result["rejected"]

        diagnostics["verified_evidence_count"] = len(
            verified
        )

        diagnostics["rejected_evidence_count"] = len(
            rejected
        )

        diagnostics["rejected_evidence"] = rejected

        if not verified:

            diagnostics["grounding_status"] = (
                "no_verified_evidence"
            )

            diagnostics["fallback_used"] = True

        elif rejected:

            diagnostics["grounding_status"] = (
                "partially_verified_excerpts"
            )

            diagnostics["fallback_used"] = True

        else:

            diagnostics["grounding_status"] = (
                "verified_excerpts"
            )

        # Do not trust the model's sufficiency
        # judgment as independent verification.
        # Return excerpts with a conservative
        # limitation statement.

        answer = self.build_extractive_answer(

            verified_evidence=verified,

            sufficient_information=False

        )

        return {

            "answer": answer,

            "verified_evidence": verified,

            "diagnostics": diagnostics

        }


grounding_validator = GroundingValidator()
