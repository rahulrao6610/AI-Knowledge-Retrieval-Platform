from config.throttles import (
    GeneralUserThrottle,
    AIQueryThrottle,
)
from collections.abc import Mapping
import logging
import re

from time import perf_counter
from uuid import UUID

from django.db import transaction

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from rest_framework.permissions import IsAuthenticated

from documents.models import Document
from documents.services.retriever import retrieval_agent

from agents.services.response_generator import (
    response_generator
)

from agents.services.query_understanding import (
    query_understanding_agent
)

from agents.services.clarification import (
    clarification_agent
)

from conversations.models import Conversation

from conversations.services.memory import (
    conversation_memory
)

from analytics.services.tracker import (
    analytics_tracker
)

logger = logging.getLogger(__name__)


class AskAgentView(APIView):

    permission_classes = [IsAuthenticated]

    throttle_classes = [
        GeneralUserThrottle,
        AIQueryThrottle,
    ]

    MAX_QUERY_LENGTH = 1500

    # -------------------------------------------------
    # 1. Calculate elapsed time
    # -------------------------------------------------

    def elapsed_ms(self, start_time):

        return round(
            (perf_counter() - start_time) * 1000,
            2
        )

    # -------------------------------------------------
    # 2. Combine clarification replies
    # -------------------------------------------------

    def combine_clarification_reply(
        self,
        query,
        conversation_history
    ):

        if len(conversation_history) < 2:
            return query

        previous_user = conversation_history[-2]
        previous_assistant = conversation_history[-1]

        if previous_user.get("role") != "user":
            return query

        if previous_assistant.get("role") != "assistant":
            return query

        previous_answer = previous_assistant.get(
            "content", ""
        ).strip()

        clarification_messages = set(
            clarification_agent.INCOMPLETE_QUERIES.values()
        )

        clarification_messages.update({

            "Could you specify which topic "
            "you would like me to explain?",

            "Which list or topic are you "
            "referring to? Please provide "
            "more details."

        })

        if previous_answer not in clarification_messages:
            return query

        current_analysis = (
            query_understanding_agent.analyze(query)
        )

        # Preserve independent questions and greetings.

        if current_analysis["intent"] != "general":
            return query

        if query.endswith("?"):
            return query

        previous_query = previous_user.get(
            "content", ""
        ).strip()

        normalized_previous = (
            query_understanding_agent.normalize(
                previous_query
            )
        )

        topic = query.strip().rstrip("?.!")

        if not topic:
            return query

        # Map incomplete questions to clear requests.

        if re.match(
            r"^(explain|describe|elaborate|tell me)",
            normalized_previous
        ):

            return f"Explain {topic}."

        if normalized_previous in {
            "define",
            "what is"
        }:

            return f"Define {topic}."

        if normalized_previous.startswith(
            ("summarize", "summarise")
        ):

            return f"Summarize {topic}."

        if normalized_previous.startswith("compare"):

            return f"Compare {topic}."

        if normalized_previous.startswith("list"):

            return f"List {topic}."

        if normalized_previous in {
            "give an example",
            "give me an example"
        }:

            return f"Give an example of {topic}."

        if normalized_previous == "how does it work":

            return f"How does {topic} work?"

        if normalized_previous == "why is it important":

            return f"Why is {topic} important?"

        if normalized_previous == "what are its advantages":

            return f"What are the advantages of {topic}?"

        if normalized_previous == "what are its disadvantages":

            return f"What are the disadvantages of {topic}?"

        # Generic fallback for other clarification replies.

        return (
            f"{previous_query.rstrip('?.!')}. "
            f"Topic: {topic}."
        )

    # -------------------------------------------------
    # 3. Check inline citation compliance
    # -------------------------------------------------

    def get_citation_status(
        self,
        answer,
        sources
    ):

        source_count = len(sources)

        citation_numbers = {

            int(number)

            for number in re.findall(
                r"\[Source\s+(\d+)\]",
                answer,
                flags=re.IGNORECASE
            )

        }

        valid_citations = sorted(

            number

            for number in citation_numbers

            if 1 <= number <= source_count

        )

        invalid_citations = sorted(

            number

            for number in citation_numbers

            if not 1 <= number <= source_count

        )

        if source_count == 0:

            citation_status = "not_applicable"

        elif invalid_citations:

            citation_status = "invalid"

        elif valid_citations:

            citation_status = "present"

        else:

            citation_status = "missing"

        return {

            "status": citation_status,

            "available_sources": source_count,

            "has_inline_citations": bool(
                valid_citations
            ),

            "cited_source_numbers": valid_citations,

            "invalid_source_numbers": invalid_citations

        }

    # -------------------------------------------------
    # 4. Save conversation and return API response
    # -------------------------------------------------
    
    def get_default_grounding_diagnostics(
        self,
        response_type
    ):

        if response_type in {
            "greeting",
            "clarification"
        }:

            grounding_status = "not_applicable"

        elif response_type == "no_results":

            grounding_status = "no_evidence"

        else:

            grounding_status = "unavailable"

        return {
            "grounding_status": grounding_status,
            "available_sources": 0,
            "verified_evidence_count": 0,
            "rejected_evidence_count": 0,
            "fallback_used": False,
            "output_format_valid": None,
            "model_reports_sufficient": None,
            "semantic_support_verified": False,
            "response_mode": "none"
        }

    
    def save_and_respond(
        self,
        user,
        conversation,
        query,
        resolved_query,
        answer,
        sources,
        retrieved_chunks,
        conversation_history,
        intent,
        response_type,
        requires_clarification=False,
        clarification_reason=None,
        document_id=None,
        retrieval_diagnostics=None,
        performance=None,
        start_time=None,
        grounding_diagnostics=None
    ):

        performance = dict(
            performance or {}
        )

        # ---------------------------------------------
        # 1. Prepare grounding diagnostics
        # ---------------------------------------------

        if grounding_diagnostics is None:

            grounding_diagnostics = (
                self.get_default_grounding_diagnostics(
                    response_type
                )
            )

        else:

            grounding_diagnostics = dict(
                grounding_diagnostics
            )

        # ---------------------------------------------
        # 2. Save conversation exchange
        # ---------------------------------------------

        save_start = perf_counter()

        with transaction.atomic():

            if conversation is None:

                conversation = (
                    conversation_memory.create_conversation(
                        user=user,
                        title=query[:100]
                    )
                )

            conversation_memory.save_exchange(
                user=user,
                conversation_id=conversation.id,
                query=query,
                answer=answer
            )

        performance["conversation_save_ms"] = (
            self.elapsed_ms(save_start)
        )

        # ---------------------------------------------
        # 3. Check citation compliance
        # ---------------------------------------------

        citation_status = self.get_citation_status(
            answer,
            sources
        )

        # ---------------------------------------------
        # 4. Calculate total response time
        # ---------------------------------------------

        if start_time is not None:

            performance["total_response_ms"] = (
                self.elapsed_ms(start_time)
            )
            
        # ---------------------------------------------
        # 4.1 Record query analytics
        # ---------------------------------------------

        analytics_start = perf_counter()

        analytics_record = analytics_tracker.track_query(

            user=user,

            conversation=conversation,

            document_id=document_id,

            intent=intent,

            response_type=response_type,

            requires_clarification=requires_clarification,

            clarification_reason=clarification_reason,

            retrieved_chunks=retrieved_chunks,

            sources=sources,

            memory_messages_used=len(
                conversation_history
            ),

            performance=performance,

            retrieval_diagnostics=retrieval_diagnostics,

            grounding_diagnostics=grounding_diagnostics,

            citation_status=citation_status

        )

        performance["analytics_tracking_ms"] = (
            self.elapsed_ms(analytics_start)
        )

        if analytics_record is None:

            logger.warning(
                "Analytics tracking failed for "
                "conversation_id=%s",
                conversation.id
            )
        # ---------------------------------------------
        # 5. Log operational information
        # ---------------------------------------------

        logger.info(
            "AI request completed: "
            "intent=%s response_type=%s "
            "retrieved_chunks=%s "
            "grounding_status=%s "
            "verified_evidence=%s "
            "fallback_used=%s "
            "performance=%s",
            intent,
            response_type,
            retrieved_chunks,
            grounding_diagnostics.get(
                "grounding_status"
            ),
            grounding_diagnostics.get(
                "verified_evidence_count", 0
            ),
            grounding_diagnostics.get(
                "fallback_used", False
            ),
            performance
        )

        # ---------------------------------------------
        # 6. Return complete API response
        # ---------------------------------------------

        return Response({

            "status": "success",

            "conversation_id": str(conversation.id),

            "document_id": document_id,

            "query": query,

            "resolved_query": resolved_query,

            "answer": answer,

            "sources": sources,

            "retrieved_chunks": retrieved_chunks,

            "memory_messages_used": len(
                conversation_history
            ),

            "intent": intent,

            "response_type": response_type,

            "requires_clarification": (
                requires_clarification
            ),

            "clarification_reason": (
                clarification_reason
            ),

            "retrieval_diagnostics": (
                retrieval_diagnostics or {}
            ),

            "performance": performance,

            "citation_status": citation_status,

            "grounding_diagnostics": (
                grounding_diagnostics
            )

        })

    # -------------------------------------------------
    # 5. Main API endpoint
    # -------------------------------------------------

    def post(self, request):

        start_time = perf_counter()

        if not isinstance(request.data, Mapping):

            return Response(
                {
                    "error": "Request body must be an object."
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        performance = {

            "memory_loading_ms": 0,

            "query_understanding_ms": 0,

            "clarification_ms": 0,

            "query_resolution_ms": 0,

            "retrieval_ms": 0,

            "generation_ms": 0

        }

        # Read request data.

        query = request.data.get("query", "")

        top_k = request.data.get("top_k", 5)

        document_id = request.data.get(
            "document_id"
        )

        conversation_id = request.data.get(
            "conversation_id"
        )

        # -------------------------------------------------
        # 6. Validate query
        # -------------------------------------------------

        if not isinstance(query, str) or not query.strip():

            return Response(
                {"error": "Please enter a question."},
                status=status.HTTP_400_BAD_REQUEST
            )

        query = query.strip()

        if len(query) > self.MAX_QUERY_LENGTH:

            return Response(
                {
                    "error": (
                        "Question must not exceed "
                        "1500 characters."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        # -------------------------------------------------
        # 7. Validate top_k
        # -------------------------------------------------

        try:

            if isinstance(top_k, bool):

                raise ValueError

            if not isinstance(top_k, (int, str)):

                raise ValueError

            top_k = int(top_k)

            if not 1 <= top_k <= 10:

                raise ValueError

        except (ValueError, TypeError):

            return Response(
                {
                    "error": (
                        "top_k must be an integer "
                        "between 1 and 10."
                    )
                },
                status=status.HTTP_400_BAD_REQUEST
            )

        try:

            # -------------------------------------------------
            # 8. Verify selected document
            # -------------------------------------------------

            if document_id is not None and document_id != "":

                try:

                    if not isinstance(document_id, str):

                        raise ValueError

                    document_id = str(
                        UUID(document_id)
                    )

                except (ValueError, TypeError):

                    return Response(
                        {"error": "Invalid document ID."},
                        status=status.HTTP_400_BAD_REQUEST
                    )

                if not Document.objects.filter(
                    id=document_id,
                    owner=request.user,
                    status="completed"
                ).exists():

                    return Response(
                        {
                            "error": (
                                "Document not found "
                                "or not ready."
                            )
                        },
                        status=status.HTTP_404_NOT_FOUND
                    )

            else:

                document_id = None

            # -------------------------------------------------
            # 9. Load conversation memory
            # -------------------------------------------------

            memory_start = perf_counter()

            conversation = None

            conversation_history = []

            if conversation_id is not None and conversation_id != "":

                try:

                    if not isinstance(conversation_id, str):

                        raise ValueError

                    conversation_id = str(
                        UUID(conversation_id)
                    )

                except (ValueError, TypeError):

                    return Response(
                        {
                            "error": (
                                "Invalid conversation ID."
                            )
                        },
                        status=status.HTTP_400_BAD_REQUEST
                    )

                conversation = (
                    conversation_memory.get_conversation(
                        user=request.user,
                        conversation_id=conversation_id
                    )
                )

                conversation_history = (
                    conversation_memory.get_recent_messages(
                        user=request.user,
                        conversation_id=conversation.id,
                        limit=6
                    )
                )

            performance["memory_loading_ms"] = (
                self.elapsed_ms(memory_start)
            )

            # -------------------------------------------------
            # 10. Query Understanding Agent
            # -------------------------------------------------

            understanding_start = perf_counter()

            query_analysis = (
                query_understanding_agent.analyze(
                    query=query,
                    conversation_history=conversation_history
                )
            )

            intent = query_analysis["intent"]

            performance["query_understanding_ms"] = (
                self.elapsed_ms(understanding_start)
            )

            # -------------------------------------------------
            # 11. Common response parameters
            # -------------------------------------------------

            response_parameters = {

                "user": request.user,

                "conversation": conversation,

                "query": query,

                "conversation_history": conversation_history,

                "document_id": document_id,

                "performance": performance,

                "start_time": start_time

            }

            # -------------------------------------------------
            # 12. Handle greetings
            # -------------------------------------------------

            if intent == "greeting":

                return self.save_and_respond(

                    **response_parameters,

                    resolved_query=query,

                    answer=(
                        "Hello! Welcome to the AI Knowledge "
                        "Platform. How can I help you with "
                        "your knowledge documents today?"
                    ),

                    sources=[],

                    retrieved_chunks=0,

                    intent=intent,

                    response_type="greeting"

                )

            # -------------------------------------------------
            # 13. Clarification Agent
            # -------------------------------------------------

            clarification_start = perf_counter()

            effective_query = (
                self.combine_clarification_reply(
                    query=query,
                    conversation_history=conversation_history
                )
            )

            is_clarification_reply = (
                effective_query != query
            )

            if is_clarification_reply:

                intent = "clarification_reply"

                # Check whether the combined question
                # still needs clarification.

                effective_analysis = (
                    query_understanding_agent.analyze(
                        query=effective_query
                    )
                )

                clarification_result = (
                    clarification_agent.analyze(
                        query_analysis=effective_analysis
                    )
                )

            else:

                clarification_result = (
                    clarification_agent.analyze(
                        query_analysis=query_analysis,
                        conversation_history=conversation_history
                    )
                )

            performance["clarification_ms"] = (
                self.elapsed_ms(clarification_start)
            )

            if clarification_result["requires_clarification"]:

                return self.save_and_respond(

                    **response_parameters,

                    resolved_query=effective_query,

                    answer=clarification_result[
                        "clarification_question"
                    ],

                    sources=[],

                    retrieved_chunks=0,

                    intent=intent,

                    response_type="clarification",

                    requires_clarification=True,

                    clarification_reason=clarification_result[
                        "reason"
                    ]

                )

            # -------------------------------------------------
            # 14. Resolve the search query
            # -------------------------------------------------

            resolution_start = perf_counter()

            if is_clarification_reply:

                resolved_query = effective_query

            elif query_analysis["is_follow_up"]:

                resolved_query = (
                    response_generator.resolve_query(
                        query=query,
                        conversation_history=conversation_history
                    )
                )

            else:

                # Preserve independent questions.

                resolved_query = query

            resolved_query = resolved_query.strip()

            if not resolved_query:

                resolved_query = query

            while resolved_query.endswith(".."):

                resolved_query = resolved_query[:-1]

            performance["query_resolution_ms"] = (
                self.elapsed_ms(resolution_start)
            )

            # -------------------------------------------------
            # 15. Retrieval Agent
            # -------------------------------------------------

            retrieval_start = perf_counter()

            retrieval_result = retrieval_agent.retrieve(

                query=resolved_query,

                top_k=top_k,

                user_id=request.user.id,

                document_id=document_id

            )

            performance["retrieval_ms"] = (
                self.elapsed_ms(retrieval_start)
            )

            retrieved_chunks = retrieval_result.get(
                "results", []
            )

            retrieval_diagnostics = retrieval_result.get(
                "diagnostics", {}
            )

            # -------------------------------------------------
            # 16. Response Generation Agent
            # -------------------------------------------------

            generation_start = perf_counter()

            generated_result = (
                response_generator.generate_answer(

                    query=query,

                    retrieved_chunks=retrieved_chunks,

                    conversation_history=conversation_history,

                    resolved_query=resolved_query

                )
            )

            performance["generation_ms"] = (
                self.elapsed_ms(generation_start)
            )

            answer = generated_result["answer"]

            sources = generated_result["sources"]

            grounding_diagnostics = (
                generated_result.get(
                    "grounding_diagnostics"
                )
            )

            response_type = (

                "answer"

                if retrieved_chunks

                else "no_results"

            )

            # -------------------------------------------------
            # 17. Save exchange and return response
            # -------------------------------------------------

            return self.save_and_respond(

                **response_parameters,

                resolved_query=resolved_query,

                answer=answer,

                sources=sources,

                retrieved_chunks=len(retrieved_chunks),

                intent=intent,

                response_type=response_type,

                retrieval_diagnostics=retrieval_diagnostics,

                grounding_diagnostics=grounding_diagnostics

            )

        # -------------------------------------------------
        # 18. Error handling
        # -------------------------------------------------

        except Conversation.DoesNotExist:

            return Response(
                {"error": "Conversation not found."},
                status=status.HTTP_404_NOT_FOUND
            )

        except RuntimeError:

            logger.exception(
                "AI Agent runtime error"
            )

            return Response(
                {
                    "error": (
                        "The AI service is temporarily "
                        "unavailable. Please check Ollama "
                        "and try again."
                    )
                },
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )

        except Exception:

            logger.exception(
                "Unexpected AI Agent error"
            )

            return Response(
                {
                    "error": (
                        "An unexpected error occurred "
                        "while processing the question."
                    )
                },
                status=status.HTTP_500_INTERNAL_SERVER_ERROR
            )
