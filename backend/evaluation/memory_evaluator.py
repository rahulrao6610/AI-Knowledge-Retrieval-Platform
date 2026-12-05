
"""
Conversation Memory and Contextual Query Evaluation.

AI-Based Knowledge Retrieval Platform
with Query Resolution System.
"""

import json

from pathlib import Path
from datetime import datetime, timezone

from django.conf import settings
from django.db import transaction
from django.contrib.auth.models import User

from rest_framework.test import APIClient

from conversations.models import (
    Conversation,
    ConversationMessage
)

from analytics.models import QueryAnalytics


class MemoryEvaluator:

    def __init__(self, username="demo_user"):

        self.user = User.objects.get(
            username=username
        )

        self.client = APIClient(
            HTTP_HOST="127.0.0.1"
        )

        self.client.force_authenticate(
            user=self.user
        )

        self.client.raise_request_exception = False

        self.results = []

        self.responses = []


    # ==========================================
    # 1. Record test results
    # ==========================================

    def check(self, name, condition):

        passed = bool(condition)

        self.results.append({

            "test": name,

            "passed": passed

        })

        print(
            name + ": "
            + ("PASS" if passed else "FAIL")
        )


    # ==========================================
    # 2. Send query to AI Agent API
    # ==========================================

    def ask(
        self,
        query,
        conversation_id=None
    ):

        payload = {

            "query": query,

            "top_k": 5

        }

        if conversation_id is not None:

            payload["conversation_id"] = str(
                conversation_id
            )

        response = self.client.post(

            "/api/agents/ask/",

            payload,

            format="json"

        )

        if response.status_code != 200:

            raise RuntimeError(

                f"Query failed: {query}\n"

                f"HTTP status: {response.status_code}\n"

                f"Response: {response.content[:500]}"

            )

        data = response.json()

        self.responses.append(data)

        print("\n" + "=" * 60)

        print("Query:", query)

        print(
            "Resolved query:",
            data.get("resolved_query")
        )

        print(
            "Conversation:",
            data.get("conversation_id")
        )

        print(
            "Memory messages:",
            data.get("memory_messages_used")
        )

        print(
            "Intent:",
            data.get("intent")
        )

        print(
            "Response type:",
            data.get("response_type")
        )

        print(
            "Answer:",
            data.get("answer")
        )

        return data


    # ==========================================
    # 3. Record database counts
    # ==========================================

    @staticmethod
    def database_counts():

        return {

            "conversations": (
                Conversation.objects.count()
            ),

            "messages": (
                ConversationMessage.objects.count()
            ),

            "analytics": (
                QueryAnalytics.objects.count()
            )

        }


    # ==========================================
    # 4. Execute conversation tests
    # ==========================================

    def run(self):

        self.results = []
        self.responses = []

        before = self.database_counts()

        with transaction.atomic():

            # ----------------------------------
            # Test scenario 1: New conversation
            # ----------------------------------

            first = self.ask("Hello")

            conversation_id = first[
                "conversation_id"
            ]

            self.check(

                "New conversation created",

                Conversation.objects.filter(

                    id=conversation_id,

                    user=self.user

                ).exists()

            )

            self.check(

                "New conversation has no prior memory",

                first["memory_messages_used"] == 0

            )

            self.check(

                "Greeting identified",

                first["response_type"] == "greeting"

            )


            # ----------------------------------
            # Test scenario 2: Ambiguous query
            # ----------------------------------

            second = self.ask(

                "Explain it",

                conversation_id

            )

            self.check(

                "Existing conversation reused",

                second["conversation_id"]
                == conversation_id

            )

            self.check(

                "Previous two messages loaded",

                second["memory_messages_used"] == 2

            )

            self.check(

                "Ambiguous query requests clarification",

                second["requires_clarification"]
                is True

            )

            self.check(

                "Clarification response type",

                second["response_type"]
                == "clarification"

            )


            # ----------------------------------
            # Test scenario 3: Clarification reply
            # ----------------------------------

            third = self.ask(

                "Normalization in DBMS",

                conversation_id

            )

            self.check(

                "Clarification reply uses four messages",

                third["memory_messages_used"] == 4

            )

            resolved = third.get(
                "resolved_query",
                ""
            ).lower()

            self.check(

                "Clarification topic preserved",

                "normalization" in resolved

            )

            self.check(

                "Original explanation intent preserved",

                "explain" in resolved

            )

            self.check(

                "Clarification successfully resolved",

                third["requires_clarification"]
                is False

            )


            # ----------------------------------
            # Test scenario 4: Topic listing
            # ----------------------------------

            fourth = self.ask(

                "What topics are covered under Databases?",

                conversation_id

            )

            self.check(

                "Six recent messages loaded",

                fourth["memory_messages_used"] == 6

            )

            self.check(

                "Independent database query preserved",

                fourth["resolved_query"]
                == fourth["query"]

            )

            self.check(

                "Database topics returned",

                "relational model"
                in fourth["answer"].lower()

            )


            # ----------------------------------
            # Test scenario 5: Ordinal reference
            # ----------------------------------

            fifth = self.ask(

                "Explain the second topic",

                conversation_id

            )

            self.check(

                "Ordinal query resolved",

                "relational model"
                in fifth["resolved_query"].lower()

            )

            self.check(

                "Memory limited to six messages",

                fifth["memory_messages_used"] == 6

            )

            self.check(

                "Ordinal query needs no clarification",

                fifth["requires_clarification"]
                is False

            )


            # ----------------------------------
            # Test scenario 6: Topic switching
            # ----------------------------------

            sixth = self.ask(

                "What is TCP?",

                conversation_id

            )

            self.check(

                "Independent TCP query unchanged",

                sixth["resolved_query"]
                == "What is TCP?"

            )

            self.check(

                "Topic switching does not request clarification",

                sixth["requires_clarification"]
                is False

            )

            self.check(

                "Conversation ID remains consistent",

                all(

                    response["conversation_id"]
                    == conversation_id

                    for response in self.responses[:6]

                )

            )


            # ----------------------------------
            # Test scenario 7: History persistence
            # ----------------------------------

            conversation = Conversation.objects.get(

                id=conversation_id,

                user=self.user

            )

            messages = list(

                ConversationMessage.objects.filter(

                    conversation=conversation

                ).order_by("created_at")

            )

            self.check(

                "All twelve messages persisted",

                len(messages) == 12

            )

            self.check(

                "User and assistant roles alternate",

                [message.role for message in messages]

                == ["user", "assistant"] * 6

            )

            self.check(

                "Original user messages preserved",

                [

                    message.content

                    for message in messages

                    if message.role == "user"

                ]

                == [

                    response["query"]

                    for response in self.responses[:6]

                ]

            )

            self.check(

                "Assistant answers preserved",

                [

                    message.content

                    for message in messages

                    if message.role == "assistant"

                ]

                == [

                    response["answer"]

                    for response in self.responses[:6]

                ]

            )


            # ----------------------------------
            # Test scenario 8: History API
            # ----------------------------------

            history_response = self.client.get(

                f"/api/conversations/{conversation_id}/"

            )

            self.check(

                "Conversation history API available",

                history_response.status_code == 200

            )

            if history_response.status_code == 200:

                history = history_response.json()

                self.check(

                    "History API restores twelve messages",

                    len(history.get("messages", []))
                    == 12

                )

            else:

                self.check(

                    "History API restores twelve messages",

                    False

                )


            # ----------------------------------
            # Test scenario 9: New chat isolation
            # ----------------------------------

            seventh = self.ask("Explain it")

            new_id = seventh["conversation_id"]

            self.check(

                "New chat has a different conversation ID",

                new_id != conversation_id

            )

            self.check(

                "New chat has zero previous memory",

                seventh["memory_messages_used"] == 0

            )

            self.check(

                "New chat does not inherit old context",

                seventh["requires_clarification"]
                is True

            )

            self.check(

                "Original conversation remains unchanged",

                ConversationMessage.objects.filter(

                    conversation_id=conversation_id

                ).count() == 12

            )


            # Roll back all temporary database records

            transaction.set_rollback(True)


        # ======================================
        # 5. Verify database cleanup
        # ======================================

        after = self.database_counts()

        self.check(

            "Database records unchanged after testing",

            before == after

        )

        passed = sum(

            item["passed"]

            for item in self.results

        )

        total = len(self.results)

        return {

            "summary": {

                "total_tests": total,

                "passed": passed,

                "failed": total - passed,

                "functional_pass_rate": (

                    passed / total

                    if total else None

                )

            },

            "database_before": before,

            "database_after": after,

            "test_results": self.results,

            "conversation_responses": self.responses

        }


# ==========================================
# 6. Run and save evaluation
# ==========================================

def run_memory_evaluation():

    evaluator = MemoryEvaluator()

    report = evaluator.run()

    report["generated_at"] = (

        datetime.now(timezone.utc).isoformat()

    )

    report["evaluation_type"] = (

        "Conversation memory functional testing"

    )

    directory = (

        Path(settings.BASE_DIR)

        / "evaluation"

        / "reports"

    )

    directory.mkdir(
        parents=True,
        exist_ok=True
    )

    timestamp = datetime.now(

        timezone.utc

    ).strftime("%Y%m%d_%H%M%S_%f")

    output_file = (

        directory

        / f"memory_evaluation_{timestamp}.json"

    )

    with output_file.open(

        "w",

        encoding="utf-8"

    ) as file:

        json.dump(

            report,

            file,

            indent=4,

            ensure_ascii=False

        )

    print("\n===== MEMORY EVALUATION SUMMARY =====")

    for key, value in report["summary"].items():

        print(f"{key}: {value}")

    print("\nDatabase before:")

    print(report["database_before"])

    print("\nDatabase after:")

    print(report["database_after"])

    print("\nReport saved:", output_file)

    return report
