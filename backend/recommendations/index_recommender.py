
def recommend_indexes(plan, query_name="Unknown Query"):
    """
    Analyze a PostgreSQL execution plan and generate
    index recommendations.
    """

    recommendations = []

    def inspect_node(node):
        node_type = node.get("Node Type", "")
        relation = node.get("Relation Name")
        filter_condition = node.get("Filter", "")

        # Sequential scan with a filter
        if node_type == "Seq Scan" and relation and filter_condition:
            rows = node.get("Actual Rows", 0)
            removed = node.get("Rows Removed by Filter", 0)
            total = rows + removed

            selectivity = (
                rows / total * 100 if total > 0 else 0
            )

            if selectivity < 20:
                recommendations.append({
                    "type": "INDEX_CANDIDATE",
                    "table": relation,
                    "reason": (
                        f"Sequential scan filters out "
                        f"{100 - selectivity:.1f}% of rows."
                    ),
                    "suggestion": (
                        "Evaluate an index on the filtered "
                        "column(s)."
                    )
                })

            elif selectivity > 50:
                recommendations.append({
                    "type": "NO_INDEX_RECOMMENDATION",
                    "table": relation,
                    "reason": (
                        "Query retrieves a large proportion "
                        "of the table."
                    ),
                    "suggestion": (
                        "Sequential scan may be more efficient "
                        "than an index scan."
                    )
                })

        # Sort operation
        if node_type == "Sort":
            recommendations.append({
                "type": "SORT_OPTIMIZATION",
                "table": relation or "Unknown",
                "reason": "Execution plan contains a Sort operation.",
                "suggestion": (
                    "Evaluate an index matching the ORDER BY "
                    "columns and sort direction."
                )
            })

        for child in node.get("Plans", []):
            inspect_node(child)

    inspect_node(plan)

    return {
        "query_name": query_name,
        "recommendations": recommendations
    }


def print_recommendations(result):
    print(f"\nRecommendations for: {result['query_name']}")

    if not result["recommendations"]:
        print("No recommendations generated.")
        return

    for index, recommendation in enumerate(
        result["recommendations"], start=1
    ):
        print(f"\n{index}. {recommendation['type']}")
        print(f"   Table: {recommendation['table']}")
        print(f"   Reason: {recommendation['reason']}")
        print(f"   Suggestion: {recommendation['suggestion']}")
