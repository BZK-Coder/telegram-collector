import aiosqlite
import aiofiles
import asyncio
import logging
import re
from datetime import datetime
from pathlib import Path
from config import config

logger = logging.getLogger(__name__)

# DB e textos/links ficam sempre locais (mesmo sem HD)
LOCAL_PATH = Path(__file__).parent / "dados_locais"
LOCAL_PATH.mkdir(exist_ok=True)
DB_PATH = LOCAL_PATH / "database.db"

def get_save_path(category: str, subdir: str = "") -> Path:
    """Retorna path no HD se disponível, senão usa pasta local."""
    hd = config.save_path
    if hd.exists():
        p = hd / category / subdir if subdir else hd / category
    else:
        p = LOCAL_PATH / category / subdir if subdir else LOCAL_PATH / category
    p.mkdir(parents=True, exist_ok=True)
    return p


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS saved_items (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                message_id INTEGER,
                chat_id INTEGER,
                chat_name TEXT,
                sender TEXT,
                date TEXT,
                category TEXT,
                type TEXT,
                content TEXT,
                file_path TEXT,
                saved_at TEXT
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS stats (
                category TEXT PRIMARY KEY,
                total_messages INTEGER DEFAULT 0,
                total_links INTEGER DEFAULT 0,
                total_files INTEGER DEFAULT 0
            )
        """)
        await db.commit()
    logger.info(f"Banco de dados iniciado em {DB_PATH}")


async def already_saved(message_id: int, chat_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute(
            "SELECT 1 FROM saved_items WHERE message_id=? AND chat_id=?",
            (message_id, chat_id)
        ) as cursor:
            return await cursor.fetchone() is not None


async def save_item(message_id, chat_id, chat_name, sender, date, category, item_type, content, file_path=None):
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            INSERT INTO saved_items (message_id, chat_id, chat_name, sender, date, category, type, content, file_path, saved_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            message_id, chat_id, chat_name, sender,
            date.isoformat() if hasattr(date, 'isoformat') else str(date),
            category, item_type, content, str(file_path) if file_path else None,
            datetime.now().isoformat()
        ))
        await db.execute("""
            INSERT INTO stats (category, total_messages, total_links, total_files)
            VALUES (?, 0, 0, 0)
            ON CONFLICT(category) DO NOTHING
        """, (category,))
        col = {"message": "total_messages", "link": "total_links", "file": "total_files"}.get(item_type, "total_messages")
        await db.execute(f"UPDATE stats SET {col} = {col} + 1 WHERE category = ?", (category,))
        await db.commit()


async def save_message_text(chat_name: str, category: str, text: str, sender: str, date: datetime):
    folder = get_save_path(category)
    fname = folder / "mensagens.md"
    timestamp = date.strftime("%Y-%m-%d %H:%M") if hasattr(date, 'strftime') else str(date)
    entry = f"\n---\n**[{timestamp}]** de `{sender}` em **{chat_name}**\n\n{text}\n"
    async with aiofiles.open(fname, "a", encoding="utf-8") as f:
        await f.write(entry)


async def save_link(chat_name: str, category: str, url: str, context: str, sender: str, date: datetime):
    folder = get_save_path(category)
    fname = folder / "links.md"
    timestamp = date.strftime("%Y-%m-%d %H:%M") if hasattr(date, 'strftime') else str(date)
    entry = f"\n- [{timestamp}] {url}\n  > {context[:120].strip()} — `{sender}` em **{chat_name}**\n"
    async with aiofiles.open(fname, "a", encoding="utf-8") as f:
        await f.write(entry)


def extract_links(text: str) -> list[str]:
    if not text:
        return []
    pattern = r'https?://[^\s<>"\')}]+'
    return re.findall(pattern, text)


async def get_stats() -> dict:
    async with aiosqlite.connect(DB_PATH) as db:
        async with db.execute("SELECT category, total_messages, total_links, total_files FROM stats") as cur:
            rows = await cur.fetchall()
    return {row[0]: {"mensagens": row[1], "links": row[2], "arquivos": row[3]} for row in rows}
