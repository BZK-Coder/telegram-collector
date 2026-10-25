"""
Lista TODOS os seus chats/canais/grupos do Telegram (incluindo arquivados).
Salva em 'meus_chats.txt' para você escolher quais monitorar.

Uso: python listar_chats.py
"""
import asyncio
from telethon import TelegramClient
from telethon.tl.types import Channel, Chat, User
from dotenv import load_dotenv
import os

load_dotenv()

client = TelegramClient(
    os.getenv("SESSION_NAME", "meu_coletor"),
    int(os.getenv("API_ID")),
    os.getenv("API_HASH")
)

async def listar_folder(folder_id, label):
    items = []
    try:
        async for dialog in client.iter_dialogs(folder=folder_id):
            entity = dialog.entity
            nome = dialog.name or "Sem nome"
            id_chat = dialog.id
            is_forum = getattr(entity, 'forum', False)
            is_bot = getattr(entity, 'bot', False)

            if isinstance(entity, Channel):
                tipo = "CANAL" if entity.broadcast else ("GRUPO-FORUM" if is_forum else "GRUPO")
            elif isinstance(entity, Chat):
                tipo = "GRUPO"
            elif isinstance(entity, User):
                tipo = "BOT" if is_bot else "PRIVADO"
            else:
                tipo = "OUTRO"

            items.append((nome, id_chat, tipo, is_forum, label))
    except Exception as e:
        print(f"  Aviso ao buscar {label}: {e}")
    return items

async def main():
    await client.start(phone=os.getenv("PHONE"))
    print("\nBuscando todos os chats (normais + arquivados)...\n")

    normais   = await listar_folder(0, "normal")
    arquivados = await listar_folder(1, "arquivado")

    todos = normais + arquivados

    # Mostrar na tela
    print("=" * 75)
    print(f"{'#':<4} {'PASTA':<12} {'TIPO':<14} {'NOME'}")
    print("=" * 75)
    for i, (nome, id_chat, tipo, is_forum, pasta) in enumerate(todos, 1):
        forum_tag = " [tópicos]" if is_forum else ""
        arq_tag   = " 📦" if pasta == "arquivado" else ""
        print(f"{i:<4} {pasta:<12} {tipo:<14} {nome}{forum_tag}{arq_tag}")

    # Salvar em arquivo com IDs
    with open("meus_chats.txt", "w", encoding="utf-8") as f:
        f.write("# TODOS OS SEUS CHATS (incluindo arquivados)\n")
        f.write("# Copie os IDs desejados para 'monitored_chats.txt'\n\n")
        f.write(f"{'#':<4} {'PASTA':<12} {'TIPO':<14} {'ID':<18} {'NOME'}\n")
        f.write("=" * 90 + "\n")
        for i, (nome, id_chat, tipo, is_forum, pasta) in enumerate(todos, 1):
            forum_tag = " [tópicos]" if is_forum else ""
            f.write(f"{i:<4} {pasta:<12} {tipo:<14} {id_chat:<18} {nome}{forum_tag}\n")

    canais_grupos = [x for x in todos if x[2] not in ("PRIVADO",)]
    print(f"\n✅ Salvo em: meus_chats.txt")
    print(f"   Normais:    {len(normais)} chats")
    print(f"   Arquivados: {len(arquivados)} chats")
    print(f"   Total:      {len(todos)} chats")
    print("\nPróximo passo:")
    print("  1. Abra 'meus_chats.txt'")
    print("  2. Copie os IDs que quer monitorar")
    print("  3. Cole em 'monitored_chats.txt' (um ID por linha)")
    await client.disconnect()

asyncio.run(main())
