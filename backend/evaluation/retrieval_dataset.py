
"""
Ground Truth Dataset for Retrieval Evaluation.

Project:
AI-Based Knowledge Retrieval Platform
with Query Resolution System.

Dataset:
50 manually labelled evaluation queries.

Development set: 30 queries
Held-out test set: 20 queries
"""


# ==================================================
# 1. Evaluation configuration
# ==================================================

EVALUATION_USERNAME = "demo_user"

BASELINE_TOP_K = 5

BASELINE_THRESHOLD = 0.25


# ==================================================
# 2. Ground truth knowledge groups
# ==================================================

KNOWLEDGE_GROUPS = {

    "K0": {

        "description": (
            "Python, Machine Learning, Deep Learning, "
            "RAG, PostgreSQL and ChromaDB"
        ),

        "chunk_ids": [
            "dcab1f2c-ae87-4102-9fe6-40b5c2bfbcc4"
        ]
    },

    "K1": {

        "description": (
            "Engineering Mathematics and Digital Logic"
        ),

        "chunk_ids": [
            "3a75f9d1-02a0-45c8-b73a-96348da62f5a",
            "3c516176-e7aa-4618-ad67-f3a38505ddf1"
        ]
    },

    "K2": {

        "description": (
            "Digital Logic, Computer Architecture, "
            "Programming, Data Structures and Algorithms"
        ),

        "chunk_ids": [
            "9327b962-6d5d-4a32-892e-e9e7622380e9",
            "0d8f0fbc-c623-4d54-b95c-086dcf32079b"
        ]
    },

    "K3": {

        "description": (
            "Algorithms, Theory of Computation, "
            "Compiler Design and Operating Systems"
        ),

        "chunk_ids": [
            "672b5dd5-15f2-4b45-83f9-db301fde1bf6",
            "bb4fcb69-c607-4b6e-bb33-37ba70578a45"
        ]
    },

    "K4": {

        "description": (
            "Databases and Computer Networks"
        ),

        "chunk_ids": [
            "c998ec58-d0d6-4e05-98a8-3cfac96ca412",
            "75750c35-ecf8-4ed4-911a-04a010b96c84"
        ]
    }
}


# ==================================================
# 3. Chunk ID to knowledge label mapping
# ==================================================

CHUNK_TO_LABEL = {

    chunk_id: label

    for label, group in KNOWLEDGE_GROUPS.items()

    for chunk_id in group["chunk_ids"]
}


# ==================================================
# 4. Evaluation query helper
# ==================================================

def make_query(
    query_id,
    query,
    category,
    relevant_labels,
    split
):

    return {

        "query_id": query_id,

        "query": query,

        "category": category,

        "relevant_labels": relevant_labels,

        "answerable": bool(relevant_labels),

        "split": split
    }


# ==================================================
# 5. Evaluation dataset
# ==================================================

EVALUATION_DATASET = [

    # ----------------------------------------------
    # Direct factual queries: 15
    # ----------------------------------------------

    make_query(
        "Q01",
        "What is machine learning?",
        "direct",
        ["K0"],
        "development"
    ),

    make_query(
        "Q02",
        "What is Retrieval Augmented Generation?",
        "direct",
        ["K0"],
        "development"
    ),

    make_query(
        "Q03",
        "What is ChromaDB used for?",
        "direct",
        ["K0"],
        "test"
    ),

    make_query(
        "Q04",
        "What are the applications of Python?",
        "direct",
        ["K0"],
        "development"
    ),

    make_query(
        "Q05",
        "List the linear algebra topics.",
        "direct",
        ["K1"],
        "development"
    ),

    make_query(
        "Q06",
        "Which probability distributions are included?",
        "direct",
        ["K1"],
        "test"
    ),

    make_query(
        "Q07",
        "What topics are covered in calculus?",
        "direct",
        ["K1"],
        "development"
    ),

    make_query(
        "Q08",
        "List the digital logic topics.",
        "direct",
        ["K1", "K2"],
        "development"
    ),

    make_query(
        "Q09",
        "What topics are covered in computer architecture?",
        "direct",
        ["K2"],
        "test"
    ),

    make_query(
        "Q10",
        "Which data structures are included?",
        "direct",
        ["K2"],
        "development"
    ),

    make_query(
        "Q11",
        "List the algorithm design techniques.",
        "direct",
        ["K2", "K3"],
        "development"
    ),

    make_query(
        "Q12",
        "What topics are included in Theory of Computation?",
        "direct",
        ["K3"],
        "test"
    ),

    make_query(
        "Q13",
        "List the compiler design topics.",
        "direct",
        ["K3"],
        "development"
    ),

    make_query(
        "Q14",
        "What are the operating system topics?",
        "direct",
        ["K3"],
        "test"
    ),

    make_query(
        "Q15",
        "Which database topics are covered in the syllabus?",
        "direct",
        ["K4"],
        "test"
    ),


    # ----------------------------------------------
    # Paraphrased queries: 10
    # ----------------------------------------------

    make_query(
        "Q16",
        "Which technology learns complex patterns using multiple neural network layers?",
        "paraphrased",
        ["K0"],
        "development"
    ),

    make_query(
        "Q17",
        "Which relational database system stores structured information?",
        "paraphrased",
        ["K0"],
        "test"
    ),

    make_query(
        "Q18",
        "Which topics involve eigenvalues and matrix decomposition?",
        "paraphrased",
        ["K1"],
        "development"
    ),

    make_query(
        "Q19",
        "Which mathematics section covers counting and recurrence relations?",
        "paraphrased",
        ["K1"],
        "test"
    ),

    make_query(
        "Q20",
        "Where are processor memory hierarchy and cache mapping discussed?",
        "paraphrased",
        ["K2"],
        "development"
    ),

    make_query(
        "Q21",
        "Which section includes fixed-point and floating-point arithmetic?",
        "paraphrased",
        ["K2"],
        "development"
    ),

    make_query(
        "Q22",
        "Where are lexical processing and intermediate code generation listed?",
        "paraphrased",
        ["K3"],
        "test"
    ),

    make_query(
        "Q23",
        "Which section covers process communication and thread synchronization?",
        "paraphrased",
        ["K3"],
        "development"
    ),

    make_query(
        "Q24",
        "Where are relational algebra and database integrity rules mentioned?",
        "paraphrased",
        ["K4"],
        "development"
    ),

    make_query(
        "Q25",
        "Which networking section includes congestion management and domain name services?",
        "paraphrased",
        ["K4"],
        "test"
    ),


    # ----------------------------------------------
    # Multiple-topic queries: 10
    # ----------------------------------------------

    make_query(
        "Q26",
        "List topics related to linear algebra and data structures.",
        "multi_topic",
        ["K1", "K2"],
        "development"
    ),

    make_query(
        "Q27",
        "What topics are covered under databases and operating systems?",
        "multi_topic",
        ["K3", "K4"],
        "development"
    ),

    make_query(
        "Q28",
        "List probability distributions and computer network protocols.",
        "multi_topic",
        ["K1", "K4"],
        "test"
    ),

    make_query(
        "Q29",
        "What are the computer architecture and compiler design topics?",
        "multi_topic",
        ["K2", "K3"],
        "development"
    ),

    make_query(
        "Q30",
        "What is machine learning and which calculus topics are listed?",
        "multi_topic",
        ["K0", "K1"],
        "test"
    ),

    make_query(
        "Q31",
        "What is ChromaDB and which data structures are in the syllabus?",
        "multi_topic",
        ["K0", "K2"],
        "development"
    ),

    make_query(
        "Q32",
        "What is deep learning and what operating system topics are listed?",
        "multi_topic",
        ["K0", "K3"],
        "development"
    ),

    make_query(
        "Q33",
        "What is RAG and which computer networking topics are included?",
        "multi_topic",
        ["K0", "K4"],
        "test"
    ),

    make_query(
        "Q34",
        "List calculus, compiler design and database topics.",
        "multi_topic",
        ["K1", "K3", "K4"],
        "development"
    ),

    make_query(
        "Q35",
        "List data structures, operating systems and computer network topics.",
        "multi_topic",
        ["K2", "K3", "K4"],
        "test"
    ),


    # ----------------------------------------------
    # Keyword queries: 5
    # ----------------------------------------------

    make_query(
        "Q36",
        "Vector embeddings semantic retrieval",
        "keyword",
        ["K0"],
        "development"
    ),

    make_query(
        "Q37",
        "Bayes theorem conditional probability",
        "keyword",
        ["K1"],
        "test"
    ),

    make_query(
        "Q38",
        "Cache mapping pipeline hazards DMA",
        "keyword",
        ["K2"],
        "development"
    ),

    make_query(
        "Q39",
        "Pumping lemma Turing machines undecidability",
        "keyword",
        ["K3"],
        "test"
    ),

    make_query(
        "Q40",
        "CIDR NAT TCP DNS HTTP",
        "keyword",
        ["K4"],
        "development"
    ),


    # ----------------------------------------------
    # Unanswerable queries: 10
    # ----------------------------------------------

    make_query(
        "Q41",
        "How do I bake a chocolate cake?",
        "unanswerable",
        [],
        "development"
    ),

    make_query(
        "Q42",
        "What are the symptoms of malaria?",
        "unanswerable",
        [],
        "test"
    ),

    make_query(
        "Q43",
        "What is the capital of Australia?",
        "unanswerable",
        [],
        "development"
    ),

    make_query(
        "Q44",
        "How does photosynthesis work in plants?",
        "unanswerable",
        [],
        "development"
    ),

    make_query(
        "Q45",
        "Who invented the telephone?",
        "unanswerable",
        [],
        "test"
    ),

    make_query(
        "Q46",
        "Which ingredients are needed to prepare biryani?",
        "unanswerable",
        [],
        "development"
    ),

    make_query(
        "Q47",
        "What causes volcanic eruptions?",
        "unanswerable",
        [],
        "test"
    ),

    make_query(
        "Q48",
        "How do I configure an SAP purchase order?",
        "unanswerable",
        [],
        "development"
    ),

    make_query(
        "Q49",
        "What is the syntax of a Java lambda expression?",
        "unanswerable",
        [],
        "test"
    ),

    make_query(
        "Q50",
        "What is the GATE 2027 application fee?",
        "unanswerable",
        [],
        "development"
    )

]


# ==================================================
# 6. Dataset access functions
# ==================================================

def get_evaluation_queries(split=None):

    if split is None:
        return list(EVALUATION_DATASET)

    if split not in {"development", "test"}:

        raise ValueError(
            "Split must be development or test."
        )

    return [

        item

        for item in EVALUATION_DATASET

        if item["split"] == split
    ]


def get_knowledge_label(chunk_id):

    return CHUNK_TO_LABEL.get(
        str(chunk_id)
    )
