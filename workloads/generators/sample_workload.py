import os
import random

import psycopg
from dotenv import load_dotenv

load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")


def generate_workload():
    with psycopg.connect(DATABASE_URL) as conn:
        with conn.cursor() as cur:
            cur.execute("""
                CREATE TABLE IF NOT EXISTS customers (
                    customer_id SERIAL PRIMARY KEY,
                    name VARCHAR(100),
                    city VARCHAR(100),
                    age INTEGER,
                    total_spent NUMERIC(12,2)
                );
            """)

            cur.execute("SELECT COUNT(*) FROM customers;")
            count = cur.fetchone()[0]

            if count == 0:
                print("Generating 20,000 customer records...")

                for batch_start in range(0, 20000, 1000):
                    records = [
                        (
                            f"Customer_{i}",
                            random.choice([
                                "Kolkata", "Delhi", "Mumbai",
                                "Bangalore", "Chennai"
                            ]),
                            random.randint(18, 70),
                            round(random.uniform(100, 100000), 2)
                        )
                        for i in range(batch_start, batch_start + 1000)
                    ]

                    cur.executemany("""
                        INSERT INTO customers
                        (name, city, age, total_spent)
                        VALUES (%s, %s, %s, %s);
                    """, records)

                print("20,000 records inserted successfully.")
            else:
                print(f"Customers table already contains {count} records.")


if __name__ == "__main__":
    generate_workload()