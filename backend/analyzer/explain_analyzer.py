
import os
import json
import psycopg
from dotenv import load_dotenv

from backend.recommendations.index_recommender import (
    recommend_indexes,
    print_recommendations
)

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


TEST_QUERIES = [
    {
        "name": "Age Range Filter",
        "sql": """
            SELECT *
            FROM customers
            WHERE age BETWEEN %s AND %s;
        """,
        "params": (25, 55)
    },
    {
        "name": "City Filter",
        "sql": """
            SELECT *
            FROM customers
            WHERE city = %s;
        """,
        "params": ("Kolkata",)
    },
    {
        "name": "Top Spending Customers",
        "sql": """
            SELECT *
            FROM customers
            ORDER BY total_spent DESC
            LIMIT 100;
        """,
        "params": ()
    }
]


def fetch_execution_plan(cur, query):
    """Execute EXPLAIN ANALYZE for a read-only query."""

    sql = "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) " + query["sql"]

    cur.execute(sql, query["params"])
    result = cur.fetchone()[0]

    if isinstance(result, str):
        result = json.loads(result)

    return result[0]["Plan"]


def print_plan(node, indent=0):
    """Print an execution-plan node and its child nodes."""

    prefix = " " * indent

    print(f"{prefix}Node Type: {node.get('Node Type')}")
    print(f"{prefix}Startup Cost: {node.get('Startup Cost')}")
    print(f"{prefix}Total Cost: {node.get('Total Cost')}")
    print(f"{prefix}Estimated Rows: {node.get('Plan Rows')}")

    if "Actual Rows" in node:
        print(f"{prefix}Actual Rows: {node['Actual Rows']}")
        print(
            f"{prefix}Actual Time: "
            f"{node.get('Actual Total Time', 0):.3f} ms"
        )

    print(
        f"{prefix}Shared Blocks Hit: "
        f"{node.get('Shared Hit Blocks', 0)}"
    )
    print(
        f"{prefix}Shared Blocks Read: "
        f"{node.get('Shared Read Blocks', 0)}"
    )

    if node.get("Index Name"):
        print(f"{prefix}Index Used: {node['Index Name']}")

    if node.get("Filter"):
        print(f"{prefix}Filter: {node['Filter']}")

    if node.get("Rows Removed by Filter") is not None:
        print(
            f"{prefix}Rows Removed by Filter: "
            f"{node['Rows Removed by Filter']}"
        )

    for child in node.get("Plans", []):
        print(f"{prefix}Child Plan:")
        print_plan(child, indent + 4)


def run_explain_analysis():
    print("\n========== DB SENTINEL ==========")
    print("SQL Execution Plan Analysis")
    print("================================")

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:

            for query in TEST_QUERIES:
                print(f"\n--- {query['name']} ---")

                plan = fetch_execution_plan(cur, query)

                print("\n--- Execution Plan ---")
                print_plan(plan)

                print("\n--- Index Recommendations ---")
                recommendation_result = recommend_indexes(
                    plan,
                    query_name=query["name"]
                )

                print_recommendations(recommendation_result)



    print("\nExecution-plan analysis completed.")
    print("================================")


if __name__ == "__main__":
    run_explain_analysis()
