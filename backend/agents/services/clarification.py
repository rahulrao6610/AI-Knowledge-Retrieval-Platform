
import re

from agents.services.query_resolver import query_resolver


class ClarificationAgent:

    INCOMPLETE_QUERIES = {

        "explain":
            "Which topic would you like me to explain?",

        "describe":
            "What would you like me to describe?",

        "define":
            "Which term would you like me to define?",

        "compare":
            "Which two concepts would you like me to compare?",

        "compare them":
            "Which two concepts would you like me to compare?",

        "summarize":
            "Which topic or document would you like me to summarize?",

        "summarise":
            "Which topic or document would you like me to summarize?",

        "list":
            "What would you like me to list?",

        "tell me more":
            "Which topic would you like to know more about?",

        "what is":
            "Which term would you like me to explain?",

        "how does it work":
            "Which concept or process are you referring to?",

        "give an example":
            "Which topic would you like an example of?",

        "give me an example":
            "Which topic would you like an example of?",

        "explain more":
            "Which topic would you like me to explain?",

        "elaborate":
            "Which topic would you like me to explain?",

        "summarize it":
            "Which topic or document would you like me to summarize?",

        "summarise it":
            "Which topic or document would you like me to summarize?",

        "why is it important":
            "Which topic are you referring to?",

        "what are its advantages":
            "Which concept would you like to know the advantages of?",

        "what are its disadvantages":
            "Which concept would you like to know the disadvantages of?"
    }

    def clarification_response(
        self,
        message,
        reason
    ):

        return {
            "requires_clarification": True,
            "clarification_question": message,
            "reason": reason
        }

    def no_clarification(self):

        return {
            "requires_clarification": False,
            "clarification_question": None,
            "reason": None
        }

    def analyze(
        self,
        query_analysis,
        conversation_history=None
    ):

        history = conversation_history or []

        query = query_analysis.get(
            "original_query", ""
        )

        normalized_query = query_analysis.get(
            "normalized_query", ""
        )

        intent = query_analysis.get(
            "intent", "general"
        )

        meaningful_context = query_analysis.get(
            "has_meaningful_context", False
        )

        # Step 1: Greetings

        if intent == "greeting":

            return self.no_clarification()

        # Step 2: Ordinal topic references

        if re.search(
            query_resolver.ORDINAL_PATTERN,
            normalized_query,
            flags=re.IGNORECASE
        ):

            resolved_query = query_resolver.resolve(
                query=query,
                conversation_history=history
            )

            if (
                resolved_query == query
                or not meaningful_context
            ):

                return self.clarification_response(
                    message=(
                        "Which list or topic are you "
                        "referring to? Please provide "
                        "more details."
                    ),
                    reason="unresolved_topic_reference"
                )

            return self.no_clarification()

        # Step 3: Handle incomplete comparisons

        if normalized_query in {
            "compare",
            "compare them"
        }:

            return self.clarification_response(
                message=self.INCOMPLETE_QUERIES[
                    normalized_query
                ],
                reason="incomplete_comparison"
            )

        # Step 4: Detect incomplete questions

        if normalized_query in self.INCOMPLETE_QUERIES:

            # Allow recognized contextual follow-ups
            # when meaningful context is available.

            if (
                meaningful_context
                and query_analysis.get(
                    "is_follow_up", False
                )
                and not query_analysis.get(
                    "requires_clarification", False
                )
            ):

                return self.no_clarification()

            return self.clarification_response(
                message=self.INCOMPLETE_QUERIES[
                    normalized_query
                ],
                reason="incomplete_query"
            )

        # Step 5: Handle missing context

        if query_analysis.get(
            "requires_clarification", False
        ):

            return self.clarification_response(
                message=(
                    "Could you specify which topic "
                    "you would like me to explain?"
                ),
                reason="missing_context"
            )

        # Step 6: Clear question

        return self.no_clarification()


clarification_agent = ClarificationAgent()
