
import re

from agents.services.query_resolver import query_resolver


class QueryUnderstandingAgent:

    GREETINGS = {
        "hi",
        "hello",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "how are you"
    }

    FOLLOW_UP_PATTERN = (
        r"\b(first|second|third|fourth|fifth|"
        r"sixth|seventh|eighth|ninth|tenth)"
        r"\s+(topic|point|item|concept)\b"
    )

    AMBIGUOUS_PATTERN = (
        r"^(explain|describe|define|summarize|"
        r"summarise|elaborate on|tell me about)"
        r"\s+(it|this|that|them)$"
    )

    CONTEXTUAL_QUERIES = {
        "tell me more",
        "explain more",
        "elaborate",
        "give an example",
        "give me an example",
        "how does it work",
        "why is it important",
        "what are its advantages",
        "what are its disadvantages",
        "compare them"
    }

    NON_CONTEXTUAL_PREFIXES = (
        "hello",
        "hi ",
        "hey ",
        "welcome",
        "good morning",
        "good afternoon",
        "good evening",
        "i could not find relevant information",
        "i couldn't find relevant information",
        "no relevant information",
        "no relevant documents",
        "could you specify",
        "could you clarify",
        "which topic",
        "which list",
        "which two concepts",
        "which term",
        "which concept",
        "what would you like me to",
        "please provide more details",
        "the uploaded documents do not provide enough",
        "the provided documents do not provide enough",
    )

    def normalize(self, text):

        return " ".join(
            text.lower().split()
        ).rstrip("?!. ")

    def has_meaningful_context(
        self,
        conversation_history
    ):

        if not conversation_history:
            return False

        last_answer = query_resolver.get_last_answer(
            conversation_history
        )

        if not last_answer:
            return False

        normalized_answer = self.normalize(
            last_answer
        )

        if normalized_answer in self.GREETINGS:
            return False

        if normalized_answer.startswith(
            self.NON_CONTEXTUAL_PREFIXES
        ):
            return False

        # Recognize valid topic lists

        topics = query_resolver.extract_topics(
            last_answer
        )

        if topics:
            return True

        # Basic heuristic for substantive answers

        if len(normalized_answer.split()) >= 5:
            return True

        return False

    def analyze(
        self,
        query,
        conversation_history=None
    ):

        # Step 1: Validate query

        if not isinstance(query, str):
            raise ValueError(
                "Query must be a string."
            )

        if not query.strip():
            raise ValueError(
                "Query cannot be empty."
            )

        # Step 2: Normalize query

        original_query = query.strip()

        normalized_query = self.normalize(
            original_query
        )

        history = conversation_history or []

        meaningful_context = (
            self.has_meaningful_context(history)
        )

        # Step 3: Default analysis

        result = {

            "original_query": original_query,

            "normalized_query": normalized_query,

            "intent": "general",

            "is_follow_up": False,

            "requires_clarification": False,

            "requires_retrieval": True,

            "has_conversation_history": bool(history),

            "has_meaningful_context": meaningful_context

        }

        # Step 4: Detect greetings

        if normalized_query in self.GREETINGS:

            result["intent"] = "greeting"

            result["requires_retrieval"] = False

            return result

        # Step 5: Detect ordinal references

        if re.search(
            self.FOLLOW_UP_PATTERN,
            normalized_query
        ):

            result["intent"] = "follow_up"

            result["is_follow_up"] = True

            resolved_query = query_resolver.resolve(
                original_query,
                history
            )

            if (
                not meaningful_context
                or resolved_query == original_query
            ):

                result["requires_clarification"] = True

                result["requires_retrieval"] = False

            return result

        # Step 6: Detect ambiguous pronouns
        # and contextual questions

        if (
            re.search(
                self.AMBIGUOUS_PATTERN,
                normalized_query
            )
            or normalized_query in self.CONTEXTUAL_QUERIES
        ):

            result["intent"] = "follow_up"

            result["is_follow_up"] = True

            if not meaningful_context:

                result["requires_clarification"] = True

                result["requires_retrieval"] = False

            return result

        # Step 7: Detect comparison

        if re.search(
            r"\b(compare|difference|differences|"
            r"versus|vs)\b",
            normalized_query
        ):

            result["intent"] = "comparison"

        # Step 8: Detect enumeration

        elif re.search(
            r"^(list|enumerate|name|mention)\b"
            r"|\bwhat (are|topics)\b",
            normalized_query
        ):

            result["intent"] = "enumeration"

        # Step 9: Detect summarization

        elif re.search(
            r"\b(summarize|summarise|summary)\b",
            normalized_query
        ):

            result["intent"] = "summarization"

        # Step 10: Detect procedural questions

        elif re.search(
            r"^(how to|how do|how does|how can)\b"
            r"|\bstep by step\b",
            normalized_query
        ):

            result["intent"] = "procedure"

        # Step 11: Detect explanation

        elif re.search(
            r"^(explain|describe|elaborate|"
            r"tell me about|why)\b",
            normalized_query
        ):

            result["intent"] = "explanation"

        # Step 12: Detect factual questions

        elif re.search(
            r"^(what|who|when|where|which|define)\b",
            normalized_query
        ):

            result["intent"] = "factual"

        return result


query_understanding_agent = QueryUnderstandingAgent()
