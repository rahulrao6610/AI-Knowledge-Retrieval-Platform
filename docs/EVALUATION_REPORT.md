
# System Evaluation Report

## 1. Project Title

AI-Based Knowledge Retrieval Platform with
Query Resolution System

## 2. Evaluation Objective

The evaluation assesses the functional behavior,
retrieval effectiveness, answer grounding,
conversation memory, security controls and
performance of the developed application.

## 3. Evaluation Environment

| Component | Configuration |
|---|---|
| Operating System | Windows |
| RAM | 8 GB |
| Dedicated GPU | Not available |
| Embedding Model | all-MiniLM-L6-v2 |
| Language Model | Qwen2.5:1.5b |
| Vector Database | ChromaDB |
| Relational Database | PostgreSQL |
| Backend | Django REST Framework |
| Frontend | Streamlit |

## 4. Retrieval Evaluation

The retrieval evaluation framework contains
50 manually labelled queries.

Dataset distribution:

| Dataset | Queries |
|---|---:|
| Development dataset | 30 |
| Held-out test dataset | 20 |
| Total | 50 |

Evaluation metrics:

- Precision at K.
- Recall at K.
- F1-score.
- Mean Reciprocal Rank.
- Hit rate.
- Returned-result precision.
- Unanswerable query rejection rate.
- Retrieval latency.

The threshold optimization framework evaluates
45 combinations of similarity thresholds and
Top-K values using the development dataset.

The held-out test dataset is reserved for final
evaluation.

Actual final retrieval scores must be obtained
from the generated local evaluation reports.

## 5. Answer Quality Evaluation

The answer evaluation framework contains 40 cases.

| Category | Cases |
|---|---:|
| Answerable questions | 25 |
| Partial answer or rejection | 4 |
| Unanswerable questions | 6 |
| Adversarial or safe-response cases | 5 |
| Total | 40 |

Evaluation criteria:

- Expected fact coverage.
- Answer correctness.
- Answer relevance.
- Answer completeness.
- Citation compliance.
- Unsupported claims.
- Correct rejection.
- Prompt injection resistance.

Automated checks identify evidence and citation
issues.

Manual review is necessary to determine semantic
correctness and unsupported-claim rates.

Final semantic accuracy and hallucination rates
are not reported here because the completed manual
evaluation results have not been verified.

## 6. Conversation Memory Evaluation

The conversation memory evaluation framework tests:

- Conversation creation.
- Conversation continuity.
- Greeting handling.
- Ambiguous query clarification.
- Clarification reply resolution.
- Ordinal topic references.
- Independent topic switching.
- Conversation history persistence.
- New conversation isolation.
- Temporary evaluation record cleanup.

The evaluation implementation was completed during
development.

The detailed numerical test summary should be obtained
from the generated memory evaluation report.

## 7. Performance Evaluation

The performance evaluation framework contains
eight query scenarios with three repetitions each.

One additional warm-up request is excluded from
the measured benchmark.

Total planned measured requests: 24.

Measurements include:

- Memory loading latency.
- Query understanding latency.
- Query resolution latency.
- Retrieval latency.
- Generation latency.
- Conversation saving latency.
- Analytics tracking latency.
- Overall API processing latency.

## 8. Observed Performance Results

The following five slowest benchmark requests
were inspected during performance analysis.

All measurements are in milliseconds.

| Query | Retrieval | Generation | API Latency |
|---|---:|---:|---:|
| ChromaDB - Run 1 | 222.01 | 5316.76 | 5565.74 |
| ChromaDB - Run 2 | 57.98 | 5193.13 | 5273.51 |
| ChromaDB - Run 3 | 57.43 | 5104.88 | 5182.21 |
| Machine Learning - Run 1 | 27.66 | 3164.36 | 3213.30 |
| Machine Learning - Run 2 | 24.70 | 3164.04 | 3210.07 |

### Performance Summary

| Metric | Observed Result |
|---|---:|
| Average retrieval latency | 77.96 ms |
| Average generation latency | 4388.63 ms |
| Average API latency | 4488.97 ms |
| Maximum observed API latency | 5565.74 ms |

These results represent the five inspected requests,
not the complete benchmark.

### Performance Analysis

Answer generation accounts for approximately 98%
of the combined processing latency in these requests.

Document retrieval contributes a comparatively
small portion of total latency.

The existing model and retrieval configuration
were retained to avoid introducing unverified
answer-quality regressions.

No measured performance improvement is claimed.

## 9. Functional Regression Testing

The final manual regression checklist contains
41 functional checks.

| Category | Passed | Total |
|---|---:|---:|
| Authentication and navigation | 5 | 5 |
| Document management | 6 | 6 |
| Knowledge retrieval and generation | 7 | 7 |
| Conversation memory | 8 | 8 |
| Grounding and security | 5 | 5 |
| Analytics dashboard | 7 | 7 |
| Session management | 3 | 3 |
| Total | 41 | 41 |

Reported functional checklist completion: 100%.

These results are based on developer-confirmed
manual testing.

The functional pass rate must not be interpreted
as AI answer accuracy.

## 10. Security Evaluation

Development testing covered:

- Unauthorized API access.
- Invalid authentication tokens.
- Cross-user document access.
- Cross-user conversation access.
- File upload validation.
- Query input validation.
- Private media access.
- Logout token invalidation.
- Failed document ingestion cleanup.

These tests do not constitute a comprehensive
production security audit.

## 11. Evaluation Report Files

Detailed evaluation reports are stored locally in:

backend/evaluation/reports/

Report types include:

- Retrieval baseline reports.
- Threshold optimization reports.
- Held-out retrieval evaluation reports.
- Grounding evaluation reports.
- Hallucination evaluation reports.
- Manual answer review CSV files.
- Final answer quality reports.
- Conversation memory evaluation reports.
- Performance evaluation reports.

Private evaluation reports should not be published
without reviewing their contents.

## 12. Evaluation Limitations

- Evaluation datasets are relatively small.
- Functional tests do not establish general AI accuracy.
- Exact quotation verification does not guarantee
  semantic correctness.
- Only five performance benchmark requests were
  inspected for this report.
- Full benchmark P95 latency remains unverified here.
- Concurrent load testing was not performed.
- CPU and peak RAM utilization were not measured.
- Manual semantic evaluation results require review.

## 13. Conclusion

The developed platform demonstrates functional
integration of authentication, document processing,
semantic retrieval, contextual query resolution,
grounded response generation and analytics.

The observed performance measurements identify
answer generation as the dominant latency contributor.

The completed functional checklist supports the
readiness of the local application for demonstration.

Additional evaluation is required before claiming
production readiness or general answer accuracy.
