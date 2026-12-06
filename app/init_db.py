"""Create the tables and demo data:  python -m app.init_db  [--no-seed]"""

import asyncio
import sys

from app import config, db


async def main():
    await db.apply_schema(seed="--no-seed" not in sys.argv)
    await db.close_pool()
    print(f"Database ready: {config.DATABASE_URL}")


if __name__ == "__main__":
    asyncio.run(main())
