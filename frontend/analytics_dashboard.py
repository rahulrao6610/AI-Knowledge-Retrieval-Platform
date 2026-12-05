
import streamlit as st
import requests
import pandas as pd
import altair as alt


# =====================================================
# 1. API COMMUNICATION
# =====================================================

def fetch_analytics(backend_url, headers, endpoint, params=None):

    response = requests.get(
        f"{backend_url}/api/analytics/{endpoint}/",
        headers=headers,
        params=params,
        timeout=(5, 20)
    )

    response.raise_for_status()

    data = response.json()

    if not isinstance(data, dict):
        raise ValueError("Unexpected analytics response.")

    if data.get("status") != "success":
        raise ValueError("Analytics request unsuccessful.")

    return data


# =====================================================
# 2. FORMATTING HELPERS
# =====================================================

def format_number(value, digits=2):

    if value is None:
        return "N/A"

    return f"{value:,.{digits}f}"


def format_percentage(value):

    if value is None:
        return "N/A"

    return f"{value:.2f}%"


def format_duration(value):

    if value is None:
        return "N/A"

    if value >= 1000:
        return f"{value / 1000:.2f} s"

    return f"{value:.2f} ms"


def format_label(value):

    return str(value).replace("_", " ").title()


def distribution_dataframe(distribution):

    return pd.DataFrame(
        [
            {
                "Category": format_label(key),
                "Count": value
            }
            for key, value in distribution.items()
        ],
        columns=["Category", "Count"]
    )


# =====================================================
# 3. REUSABLE CHARTS
# =====================================================

def show_donut_chart(distribution):

    df = distribution_dataframe(distribution)

    if df.empty or df["Count"].sum() == 0:
        st.info("No activity available.")
        return

    chart = (
        alt.Chart(df)
        .mark_arc(
            innerRadius=65,
            outerRadius=110
        )
        .encode(
            theta=alt.Theta("Count:Q"),
            color=alt.Color(
                "Category:N",
                title="Category"
            ),
            tooltip=[
                alt.Tooltip("Category:N"),
                alt.Tooltip("Count:Q")
            ]
        )
        .properties(height=300)
    )

    st.altair_chart(
        chart,
        width="stretch"
    )


def show_bar_chart(distribution):

    df = distribution_dataframe(distribution)

    if df.empty:
        st.info("No activity available.")
        return

    chart = (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=5)
        .encode(
            x=alt.X(
                "Count:Q",
                title="Number of requests"
            ),
            y=alt.Y(
                "Category:N",
                sort="-x",
                title=None
            ),
            color=alt.Color(
                "Category:N",
                legend=None
            ),
            tooltip=[
                "Category:N",
                "Count:Q"
            ]
        )
        .properties(height=280)
    )

    st.altair_chart(
        chart,
        width="stretch"
    )


# =====================================================
# 4. OVERVIEW TAB
# =====================================================

def show_overview(summary_data):

    summary = summary_data["summary"]

    st.subheader("Knowledge Platform Overview")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Total Queries",
        summary["total_queries"]
    )

    col2.metric(
        "Document Answers",
        summary["total_answers"]
    )

    col3.metric(
        "Conversations",
        summary["total_conversations"]
    )

    col4.metric(
        "Selected Documents",
        summary["total_documents"],
        help="Distinct explicitly selected documents "
             "associated with recorded requests."
    )

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Avg. Response Time",
        format_duration(
            summary["average_response_ms"]
        )
    )

    col2.metric(
        "Avg. Source Similarity",
        format_percentage(
            summary["average_similarity_percentage"]
        )
    )

    col3.metric(
        "Verified Evidence",
        summary["total_verified_evidence"]
    )

    col4.metric(
        "Citation Compliance",
        format_percentage(
            summary["citation_compliance_percentage"]
        )
    )

    st.divider()

    left, right = st.columns(2)

    with left:

        st.subheader("Response Distribution")

        show_donut_chart(
            summary_data["response_distribution"]
        )

    with right:

        st.subheader("Query Intent Distribution")

        show_bar_chart(
            summary_data["intent_distribution"]
        )

    st.divider()

    st.subheader("Query Resolution Summary")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Clarification Requests",
        summary["total_clarifications"]
    )

    col2.metric(
        "No-result Responses",
        summary["total_no_results"]
    )

    col3.metric(
        "Evidence Coverage",
        format_percentage(
            summary["evidence_coverage_percentage"]
        )
    )

    st.caption(
        "Overview metrics include all recorded requests. "
        "Similarity and evidence coverage are not "
        "measurements of factual answer accuracy."
    )


# =====================================================
# 5. PERFORMANCE TAB
# =====================================================

def show_performance(performance_data):

    metrics = performance_data["performance"]

    st.subheader("System Performance")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average Response",
        format_duration(
            metrics["average_response_ms"]
        )
    )

    col2.metric(
        "Fastest Response",
        format_duration(
            metrics["minimum_response_ms"]
        )
    )

    col3.metric(
        "Slowest Response",
        format_duration(
            metrics["maximum_response_ms"]
        )
    )

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Average Retrieval",
        format_duration(
            metrics["average_retrieval_ms"]
        )
    )

    col2.metric(
        "Average Generation",
        format_duration(
            metrics["average_generation_ms"]
        )
    )

    col3.metric(
        "Average Query Resolution",
        format_duration(
            metrics["average_resolution_ms"]
        )
    )

    st.divider()

    st.subheader("Response Time by Request Type")

    rows = performance_data.get(
        "performance_by_response_type", []
    )

    if rows:

        df = pd.DataFrame(rows)

        df["Response Type"] = df[
            "response_type"
        ].map(format_label)

        chart = (
            alt.Chart(df)
            .mark_bar(cornerRadiusEnd=5)
            .encode(
                x=alt.X(
                    "Response Type:N",
                    title=None,
                    sort="-y"
                ),
                y=alt.Y(
                    "average_response_ms:Q",
                    title="Average response time (ms)"
                ),
                color=alt.Color(
                    "Response Type:N",
                    legend=None
                ),
                tooltip=[
                    alt.Tooltip("Response Type:N"),
                    alt.Tooltip(
                        "average_response_ms:Q",
                        title="Average time (ms)",
                        format=".2f"
                    ),
                    alt.Tooltip(
                        "total:Q",
                        title="Requests"
                    )
                ]
            )
            .properties(height=320)
        )

        st.altair_chart(
            chart,
            width="stretch"
        )

    else:

        st.info("No performance records available.")

    st.divider()

    st.subheader("Retrieval and Memory Performance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Average Retrieved Chunks",
        format_number(
            metrics["average_retrieved_chunks"]
        )
    )

    col2.metric(
        "Average Similarity",
        format_number(
            metrics["average_similarity"],
            4
        )
    )

    col3.metric(
        "Maximum Similarity",
        format_number(
            metrics["maximum_similarity"],
            4
        )
    )

    col4.metric(
        "Average Memory Messages",
        format_number(
            metrics["average_memory_messages"]
        )
    )

    st.caption(
        "Retrieval averages include initial model loading. "
        "Generation averages include direct extraction. "
        "Different stages use different applicable request "
        "groups, so their averages should not be added "
        "to calculate total response time."
    )


# =====================================================
# 6. GROUNDING TAB
# =====================================================

def show_grounding(grounding_data):

    grounding = grounding_data["grounding"]
    fallback = grounding_data["fallback"]
    citations = grounding_data["citations"]

    st.subheader("Answer Grounding and Evidence")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Verified Evidence",
        grounding["total_verified_evidence"]
    )

    col2.metric(
        "Rejected Evidence",
        grounding["total_rejected_evidence"]
    )

    col3.metric(
        "Evidence-bearing Answers",
        grounding["evidence_bearing_answers"]
    )

    col4.metric(
        "Evidence Coverage",
        format_percentage(
            grounding["evidence_coverage_percentage"]
        )
    )

    left, right = st.columns(2)

    with left:

        st.subheader("Grounding Distribution")

        show_donut_chart(
            grounding_data["grounding_distribution"]
        )

    with right:

        st.subheader("Response Generation Modes")

        show_bar_chart(
            grounding_data["response_mode_distribution"]
        )

    st.divider()

    st.subheader("Fallback Recovery")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Fallback Used",
        fallback["fallback_used"]
    )

    col2.metric(
        "Successful Recoveries",
        fallback["fallback_recovered"]
    )

    col3.metric(
        "Without Recovery",
        fallback["fallback_without_recovery"]
    )

    col4.metric(
        "Recovery Rate",
        format_percentage(
            fallback["fallback_recovery_percentage"]
        )
    )

    st.caption(
        "Fallback usage includes no-evidence responses. "
        "Successful recovery means deterministic evidence "
        "extraction recovered a verified excerpt."
    )

    st.divider()

    st.subheader("Citation Compliance")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Valid Citation Responses",
        citations["valid_citations"]
    )

    col2.metric(
        "Missing Citations",
        citations["missing_citations"]
    )

    col3.metric(
        "Invalid Citations",
        citations["invalid_citations"]
    )

    col4.metric(
        "Citation Compliance",
        format_percentage(
            citations["citation_compliance_percentage"]
        )
    )

    show_donut_chart(
        grounding_data["citation_distribution"]
    )

    st.metric(
        "Semantically Verified Responses",
        grounding["semantic_support_verified"]
    )

    st.info(
        "Verified excerpts confirm that evidence exists "
        "in the uploaded documents. Citation compliance "
        "checks citation references. Neither metric alone "
        "establishes factual answer accuracy."
    )


# =====================================================
# 7. TRENDS TAB
# =====================================================

def show_trends(trends_data):

    st.subheader("Daily Query Activity")

    st.caption(
        f"Period: {trends_data['start_date']} to "
        f"{trends_data['end_date']} | "
        f"Timezone: {trends_data['timezone']}"
    )

    st.metric(
        "Queries in Selected Period",
        trends_data["total_queries"]
    )

    df = pd.DataFrame(
        trends_data.get("trends", [])
    )

    if df.empty:

        st.info("No trend data available.")
        return

    df["date"] = pd.to_datetime(df["date"])

    activity_chart = (
        alt.Chart(df)
        .mark_line(
            point=True,
            strokeWidth=3
        )
        .encode(
            x=alt.X(
                "date:T",
                title="Date",
                axis=alt.Axis(format="%d %b")
            ),
            y=alt.Y(
                "total_queries:Q",
                title="Total queries"
            ),
            tooltip=[
                alt.Tooltip(
                    "date:T",
                    format="%d %b %Y"
                ),
                alt.Tooltip(
                    "total_queries:Q",
                    title="Queries"
                ),
                alt.Tooltip(
                    "verified_evidence:Q",
                    title="Verified evidence"
                )
            ]
        )
        .properties(height=300)
    )

    st.altair_chart(
        activity_chart,
        width="stretch"
    )

    st.subheader("Daily Response Distribution")

    response_df = df.melt(
        id_vars=["date"],
        value_vars=[
            "answers",
            "clarifications",
            "greetings",
            "no_results"
        ],
        var_name="Response Type",
        value_name="Count"
    )

    response_df["Response Type"] = response_df[
        "Response Type"
    ].map(format_label)

    response_chart = (
        alt.Chart(response_df)
        .mark_bar()
        .encode(
            x=alt.X(
                "date:T",
                title="Date",
                timeUnit="yearmonthdate"
            ),
            y=alt.Y(
                "Count:Q",
                title="Requests",
                stack="zero"
            ),
            color="Response Type:N",
            tooltip=[
                alt.Tooltip(
                    "date:T",
                    format="%d %b %Y"
                ),
                "Response Type:N",
                "Count:Q"
            ]
        )
        .properties(height=300)
    )

    st.altair_chart(
        response_chart,
        width="stretch"
    )

    st.subheader("Daily Average Response Time")

    timing_df = df.dropna(
        subset=["average_response_ms"]
    )

    if timing_df.empty:

        st.info("No response timings in this period.")

    else:

        timing_chart = (
            alt.Chart(timing_df)
            .mark_line(point=True)
            .encode(
                x=alt.X(
                    "date:T",
                    title="Date"
                ),
                y=alt.Y(
                    "average_response_ms:Q",
                    title="Average response time (ms)"
                ),
                tooltip=[
                    alt.Tooltip(
                        "date:T",
                        format="%d %b %Y"
                    ),
                    alt.Tooltip(
                        "average_response_ms:Q",
                        format=".2f"
                    )
                ]
            )
            .properties(height=280)
        )

        st.altair_chart(
            timing_chart,
            width="stretch"
        )

    st.caption(
        "The date-range selector applies only to daily "
        "trends. Other dashboard metrics are all-time."
    )


# =====================================================
# 8. RECENT ACTIVITY AND CSV EXPORT
# =====================================================

def show_recent_activity(recent_data):

    st.subheader("Recent Query Activity")

    st.caption(
        f"Showing {recent_data['returned_records']} "
        f"of {recent_data['total_records']} records."
    )

    records = recent_data.get("records", [])

    if not records:

        st.info(
            "No analytics records yet. "
            "Submit a question using AI Chat."
        )

        return

    raw_df = pd.DataFrame(records)

    df = raw_df.copy()

    # Convert displayed timestamps from UTC to IST.

    df["created_at"] = (
        pd.to_datetime(
            df["created_at"],
            utc=True,
            errors="coerce"
        )
        .dt.tz_convert("Asia/Kolkata")
        .dt.strftime("%d-%m-%Y %H:%M:%S")
    )

    for column in [
        "intent",
        "response_type",
        "grounding_status",
        "citation_status"
    ]:

        df[column] = df[column].map(
            format_label
        )

    df["average_similarity"] = (
        df["average_similarity"]
        .map(
            lambda value:
                "N/A"
                if pd.isna(value)
                else f"{value * 100:.2f}%"
        )
    )

    df["total_response_ms"] = (
        df["total_response_ms"]
        .map(format_duration)
    )

    display_columns = {

        "created_at": "Time (IST)",

        "intent": "Intent",

        "response_type": "Response Type",

        "retrieved_chunks": "Retrieved Chunks",

        "average_similarity": "Similarity",

        "total_response_ms": "Response Time",

        "grounding_status": "Grounding Status",

        "verified_evidence_count": "Evidence Items",

        "citation_status": "Citation Status",

        "fallback_recovered": "Fallback Recovered"

    }

    display_df = df[
        list(display_columns)
    ].rename(
        columns=display_columns
    )

    st.dataframe(
        display_df,
        width="stretch",
        hide_index=True
    )

    st.divider()

    st.subheader("Export Analytics")

    csv_data = raw_df.to_csv(
        index=False
    ).encode("utf-8-sig")

    st.download_button(
        label="Download Analytics CSV",
        data=csv_data,
        file_name="query_analytics.csv",
        mime="text/csv"
    )

    st.caption(
        "The CSV contains the selected recent records "
        "with original API values and UTC timestamps."
    )


# =====================================================
# 9. MAIN ANALYTICS DASHBOARD
# =====================================================

def show_analytics_dashboard(
    backend_url,
    headers
):

    st.title("Analytics Dashboard")

    st.write(
        "Monitor query resolution, retrieval performance, "
        "answer grounding and knowledge platform activity."
    )

    col1, col2, col3 = st.columns([2, 2, 1])

    with col1:

        days = st.selectbox(
            "Trend Period",
            options=[7, 14, 30, 90],
            format_func=lambda value:
                f"Last {value} days",
            key="analytics_days"
        )

    with col2:

        recent_limit = st.selectbox(
            "Recent Records",
            options=[10, 25, 50, 100],
            key="analytics_limit"
        )

    with col3:

        st.write("")

        st.button(
            "Refresh Analytics",
            key="analytics_refresh",
            width="stretch"
        )

    # Fetch current user data on every dashboard rerun.
    # No shared analytics cache is used.

    try:

        with st.spinner("Loading analytics..."):

            summary_data = fetch_analytics(
                backend_url,
                headers,
                "summary"
            )

            performance_data = fetch_analytics(
                backend_url,
                headers,
                "performance"
            )

            grounding_data = fetch_analytics(
                backend_url,
                headers,
                "grounding"
            )

            trends_data = fetch_analytics(
                backend_url,
                headers,
                "trends",
                params={"days": days}
            )

            recent_data = fetch_analytics(
                backend_url,
                headers,
                "recent",
                params={"limit": recent_limit}
            )

    except requests.HTTPError as error:

        status_code = (
            error.response.status_code
            if error.response is not None
            else None
        )

        if status_code in (401, 403):

            st.error(
                "Authentication failed. "
                "Please log out and log in again."
            )

        else:

            st.error(
                f"Analytics API error: HTTP {status_code}"
            )

        return

    except requests.RequestException:

        st.error(
            "Unable to connect to the analytics API. "
            "Check whether Django is running."
        )

        return

    except ValueError:

        st.error(
            "Unexpected analytics API response."
        )

        return

    st.success("Analytics loaded successfully.")

    if summary_data["summary"]["total_queries"] == 0:

        st.info(
            "No recorded queries yet. Use AI Chat "
            "to start generating analytics."
        )

    st.divider()

    tabs = st.tabs([
        "Overview",
        "Performance",
        "Grounding",
        "Daily Trends",
        "Recent Activity"
    ])

    with tabs[0]:

        show_overview(summary_data)

    with tabs[1]:

        show_performance(performance_data)

    with tabs[2]:

        show_grounding(grounding_data)

    with tabs[3]:

        show_trends(trends_data)

    with tabs[4]:

        show_recent_activity(recent_data)
