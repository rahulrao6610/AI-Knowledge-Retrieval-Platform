
import re


class QueryResolver:

    ORDINALS = {
        "first": 1,
        "second": 2,
        "third": 3,
        "fourth": 4,
        "fifth": 5,
        "sixth": 6,
        "seventh": 7,
        "eighth": 8,
        "ninth": 9,
        "tenth": 10
    }

    ORDINAL_PATTERN = (
        r"\b(first|second|third|fourth|fifth|"
        r"sixth|seventh|eighth|ninth|tenth)"
        r"\s+(?:topic|point|item|concept)\b"
    )

    LIST_PATTERN = (
    r"^(?:[-*\u2022]\s+|\d+[.)]\s+)(.+)$"
    )

    def clean_topic(self, topic):

        topic = re.sub(
          r"\[Source\s+\d+\]",
          "",
          topic,
          flags=re.IGNORECASE
        )

        topic = topic.replace("**", "")
        topic = topic.replace("__", "")
        topic = topic.replace("`", "")

        topic = " ".join(topic.split())

        return topic.strip().strip('"').rstrip(".;")

    def is_heading(self, line):

        cleaned = self.clean_topic(line)

        return (
            cleaned.endswith(":")
            or cleaned.startswith("#")
        )

    def is_plain_topic(self, line):

        line = self.clean_topic(line)

        if not line:
            return False

        if self.is_heading(line):
            return False

        if len(line) > 160:
            return False

        if len(line.split()) > 20:
            return False

        if re.match(
            r"^(the following|these topics|"
            r"under the|here are|in conclusion|"
            r"source|retrieved passages)",
            line,
            flags=re.IGNORECASE
        ):
            return False

        if line.endswith("?"):
            return False

        return True

    def extract_topics(self, text):

        if not isinstance(text, str):
            return []

        if text.startswith(
            "Relevant excerpts from the uploaded documents:"
        ):
            return []

        lines = [
            line.strip()
            for line in text.splitlines()
            if line.strip()
        ]

        # 1. Extract numbered or bulleted lists

        topics = []
        started = False

        for line in lines:

            match = re.match(
                self.LIST_PATTERN,
                line
            )

            if match:

                started = True

                topic = self.clean_topic(
                    match.group(1)
                )

                if topic:
                    topics.append(topic)

            elif started:
                break

        if topics:
            return topics

        # 2. Extract plain-text lists
        # appearing below a heading

        topics = []
        heading_found = False

        for line in lines:

            if self.is_heading(line):

                if topics:
                    break

                heading_found = True
                continue

            if not heading_found:
                continue

            if self.is_plain_topic(line):

                topic = self.clean_topic(line)

                if topic:
                    topics.append(topic)

            elif topics:
                break

        if len(topics) >= 2:
            return topics

        return []

    def get_last_answer(self, conversation_history):

        for message in reversed(
            conversation_history or []
        ):

            if message.get("role") == "assistant":

                return message.get(
                    "content", ""
                )

        return ""

    def resolve(self, query, conversation_history):

        if not conversation_history:
            return query

        match = re.search(
            self.ORDINAL_PATTERN,
            query,
            flags=re.IGNORECASE
        )

        if not match:
            return query

        position = self.ORDINALS[
            match.group(1).lower()
        ]

        last_answer = self.get_last_answer(
            conversation_history
        )

        topics = self.extract_topics(
            last_answer
        )

        if not topics:
            return query

        if position > len(topics):
            return query

        selected_topic = topics[position - 1]

        resolved_query = re.sub(
            self.ORDINAL_PATTERN,
            lambda _: selected_topic,
            query,
            count=1,
            flags=re.IGNORECASE
        )

        resolved_query = resolved_query.strip()

        while resolved_query.endswith(".."):
            resolved_query = resolved_query[:-1]

        return resolved_query


query_resolver = QueryResolver()
