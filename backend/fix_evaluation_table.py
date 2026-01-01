"""
Script to fix the rag_evaluation_runs table by adding missing columns.
Run this once to update the existing table structure.
"""

import asyncio
from sqlalchemy import text
from app.core.database import engine
from app.core.config import settings


async def fix_table():
    """Add missing columns to rag_evaluation_runs table."""
    async with engine.begin() as conn:
        # Use autocommit for DDL statements
        await conn.execute(text("COMMIT"))
        print("Checking rag_evaluation_runs table structure...")
        
        # Check if table exists
        check_table = await conn.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_schema = 'public' 
                AND table_name = 'rag_evaluation_runs'
            );
        """))
        table_exists = check_table.scalar()
        
        if not table_exists:
            print("Table doesn't exist. It will be created on next server start.")
            return
        
        # Check if config column exists
        check_config = await conn.execute(text("""
            SELECT EXISTS (
                SELECT FROM information_schema.columns 
                WHERE table_schema = 'public' 
                AND table_name = 'rag_evaluation_runs' 
                AND column_name = 'config'
            );
        """))
        config_exists = check_config.scalar()
        
        if not config_exists:
            print("Adding missing 'config' column...")
            await conn.execute(text("""
                ALTER TABLE rag_evaluation_runs 
                ADD COLUMN config JSONB NOT NULL DEFAULT '{}'::jsonb;
            """))
            print("[OK] Added 'config' column")
        else:
            print("[OK] 'config' column already exists")
        
        # Check other columns that might be missing
        columns_to_check = [
            ('aggregated_metrics', 'JSONB', "DEFAULT '{}'::jsonb"),
            ('charts', 'JSONB', "DEFAULT '{}'::jsonb"),
            ('production_ready', 'BOOLEAN', 'DEFAULT FALSE'),
            ('pass_fail_summary', 'TEXT', ''),
            ('status', 'VARCHAR', "DEFAULT 'queued'"),
            ('run_ts', 'TIMESTAMP WITH TIME ZONE', "DEFAULT NOW()"),
        ]
        
        for col_name, col_type, default in columns_to_check:
            check_col = await conn.execute(text(f"""
                SELECT EXISTS (
                    SELECT FROM information_schema.columns 
                    WHERE table_schema = 'public' 
                    AND table_name = 'rag_evaluation_runs' 
                    AND column_name = '{col_name}'
                );
            """))
            col_exists = check_col.scalar()
            
            if not col_exists:
                print(f"Adding missing '{col_name}' column...")
                default_clause = f" {default}" if default else ""
                await conn.execute(text(f"""
                    ALTER TABLE rag_evaluation_runs 
                    ADD COLUMN {col_name} {col_type}{default_clause};
                """))
                print(f"[OK] Added '{col_name}' column")
            else:
                print(f"[OK] '{col_name}' column already exists")
        
        print("\n[SUCCESS] Table structure is now up to date!")
        print("You can restart your server now.")


if __name__ == "__main__":
    print(f"Connecting to database: {settings.get_database_url()[:50]}...")
    asyncio.run(fix_table())

