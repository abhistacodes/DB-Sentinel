import os
import random
import psycopg
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def run_workload(iterations=200):
    queries = [
        (
            "SELECT * FROM customers WHERE city = %s",
            lambda: (random.choice([
                "Kolkata", "Delhi", "Mumbai", "Bangalore", "Chennai"
            ]),)
        ),
        (
            "SELECT * FROM customers WHERE age BETWEEN %s AND %s",
            lambda: (random.randint(18, 30), random.randint(50, 70))
        ),
        (
            "SELECT AVG(total_spent) FROM customers WHERE city = %s",
            lambda: (random.choice([
                "Kolkata", "Delhi", "Mumbai", "Bangalore", "Chennai"
            ]),)
        ),
        (
            "SELECT city, COUNT(*) FROM customers GROUP BY city",
            lambda: ()
        ),
        (
            "SELECT * FROM customers ORDER BY total_spent DESC LIMIT 100",
            lambda: ()
        )
    ]

    print(f"Running {iterations} queries...")

    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            for i in range(iterations):
                query, params = random.choice(queries)
                cur.execute(query, params())
                cur.fetchall()

                if (i + 1) % 50 == 0:
                    print(f"Executed {i + 1} queries")

    print("Workload completed successfully.")


if __name__ == "__main__":
    run_workload()