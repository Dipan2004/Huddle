# backend/setup_pg.py
import asyncio
import asyncpg


async def main():
    c = await asyncpg.connect("postgresql://postgres@localhost:5432/postgres", timeout=5)
    try:
        await c.execute("CREATE ROLE teamhub LOGIN PASSWORD 'teamhub'")
        print("role created")
    except asyncpg.DuplicateObjectError:
        print("role exists")
    try:
        await c.execute("CREATE DATABASE teamhub OWNER teamhub")
        print("db created")
    except asyncpg.DuplicateDatabaseError:
        print("db exists")
    await c.close()

asyncio.run(main())
