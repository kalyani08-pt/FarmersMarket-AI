
from pathlib import Path

from database import (
    get_db_connection,
    init_pool,
    close_pool
)


BASE_DIR = Path(__file__).resolve().parent

SCHEMA_PATH = BASE_DIR / "schema.sql"

EXPECTED_TABLES = {
    "users",
    "farmer_profiles",
    "customer_profiles",
    "categories",
    "products",
    "cart_items",
    "orders",
    "order_items"
}


def initialize_database():

    if not SCHEMA_PATH.exists():

        raise FileNotFoundError(
            "schema.sql was not found."
        )

    schema = SCHEMA_PATH.read_text(
        encoding="utf-8"
    )

    try:

        print("Connecting to PostgreSQL...")

        init_pool()

        with get_db_connection() as conn:

            print("Initializing marketplace schema...")

            conn.execute(
                schema,
                prepare=False
            )

            rows = conn.execute(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                """
            ).fetchall()

            existing_tables = {
                row["table_name"]
                for row in rows
            }

            missing_tables = (
                EXPECTED_TABLES - existing_tables
            )

            if missing_tables:

                raise RuntimeError(
                    f"Missing tables: {missing_tables}"
                )

            categories = conn.execute(
                "SELECT COUNT(*) AS total FROM categories"
            ).fetchone()

        print("\nDatabase initialization successful!")

        print("\nVerified tables:")

        for table in sorted(EXPECTED_TABLES):

            print(f"PASS: {table}")

        print(f"\nTotal required tables: {len(EXPECTED_TABLES)}")

        print(
            f"Available categories: {categories['total']}"
        )

    finally:

        close_pool()


if __name__ == "__main__":

    initialize_database()
