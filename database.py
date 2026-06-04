import aiosqlite
import json

async def init_db():
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS context 
            (user_id INTEGER PRIMARY KEY, messages TEXT)
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS stats 
            (id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, 
             message_type TEXT, rating INTEGER DEFAULT 0)
        """)
        await db.commit()

async def get_context(user_id):
    async with aiosqlite.connect("bot_data.db") as db:
        async with db.execute("SELECT messages FROM context WHERE user_id = ?", (user_id,)) as cursor:
            row = await cursor.fetchone()
            return json.loads(row[0]) if row else []  # ✅ исправлено: row[0]

async def save_context(user_id, messages):
    messages = messages[-10:]
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("INSERT OR REPLACE INTO context (user_id, messages) VALUES (?, ?)",
                         (user_id, json.dumps(messages)))
        await db.commit()

async def log_stat(user_id, msg_type):
    async with aiosqlite.connect("bot_data.db") as db:
        await db.execute("INSERT INTO stats (user_id, message_type) VALUES (?, ?)", (user_id, msg_type))
        await db.commit()