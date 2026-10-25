import logging
import asyncio
from pathlib import Path
from datetime import datetime

from telethon import TelegramClient, events
from telethon.tl.types import (
    MessageMediaDocument, MessageMediaPhoto,
    DocumentAttributeFilename, DocumentAttributeVideo, DocumentAttributeAudio
)

from config import config
from categorizer import categorize, is_relevant, best_category
from storage import (
    init_db, already_saved, save_item,
    save_message_text, save_link, extract_links, get_save_path
)

logger = logging.getLogger(__name__)


class TelegramCollector:
    def __init__(self):
        self.client = TelegramClient(
            config.session_name,
            config.api_id,
            config.api_hash
        )
        self.monitored_chats = config.get_monitored_chats()

    async def start(self, scan_history=False):
        await init_db()
        await self.client.start(phone=config.phone)
        me = await self.client.get_me()
        logger.info(f"Conectado como: {me.first_name} (@{me.username})")
        logger.info(f"Salvando em: {config.save_path}")

        if scan_history:
            await self._scan_history()

        self.client.add_event_handler(self._on_message, events.NewMessage())
        logger.info("Monitorando mensagens em tempo real... Pressione Ctrl+C para parar.")
        await self.client.run_until_disconnected()

    # ------------------------------------------------------------------ #
    #  Processamento principal de cada mensagem                           #
    # ------------------------------------------------------------------ #

    async def _process_message(self, msg, chat, chat_name: str, sender_name: str, skip_filter: bool = False) -> bool:
        """Lógica central: analisa e salva uma mensagem. Retorna True se salvou algo."""
        if not msg:
            return False

        chat_id = getattr(chat, 'id', 0)
        date = msg.date or datetime.now()
        text = msg.text or msg.message or ""
        salvou = False

        # Filtrar por chats monitorados (skip_filter=True quando scan já resolveu o chat)
        if not skip_filter and not config.monitor_all and self.monitored_chats:
            username = getattr(chat, 'username', '') or ''
            raw_id   = str(chat_id)
            full_id  = f"-100{abs(chat_id)}"   # formato Telegram: -100XXXXXXXXX
            match = (
                username in self.monitored_chats or
                raw_id  in self.monitored_chats or
                full_id in self.monitored_chats or
                str(-abs(chat_id)) in self.monitored_chats or
                any(m.lower() in chat_name.lower()
                    for m in self.monitored_chats
                    if not m.lstrip('-').isdigit())
            )
            if not match:
                return False

        # Evitar duplicatas
        if await already_saved(msg.id, chat_id):
            return False

        # Processar mídia (arquivos)
        if msg.media:
            await self._handle_media(msg, chat_id, chat_name, sender_name, date, text)
            salvou = True

        # Processar links no texto
        links = extract_links(text)
        for url in links:
            cats = categorize(text + " " + url)
            cat = cats[0] if cats else "outros"
            await save_link(chat_name, cat, url, text, sender_name, date)
            await save_item(msg.id, chat_id, chat_name, sender_name, date, cat, "link", url)
            logger.info(f"[LINK][{cat}] {url[:80]} — {chat_name}")
            salvou = True

        # Salvar texto relevante (sem link, sem mídia)
        is_saved_messages = (chat_name == "Saved Messages")
        if text and not links and not msg.media and (is_saved_messages or is_relevant(text)):
            cats = categorize(text)
            cat = cats[0] if cats else "outros"
            await save_message_text(chat_name, cat, text, sender_name, date)
            await save_item(msg.id, chat_id, chat_name, sender_name, date, cat, "message", text[:500])
            logger.info(f"[MSG][{cat}] {text[:60]}... — {chat_name}")
            salvou = True

        # Salvar mídia do Saved Messages mesmo sem relevância
        if is_saved_messages and msg.media and not salvou:
            await self._handle_media(msg, chat_id, chat_name, sender_name, date, text)
            salvou = True

        return salvou

    # ------------------------------------------------------------------ #
    #  Handler de mensagens novas (tempo real)                            #
    # ------------------------------------------------------------------ #

    async def _on_message(self, event):
        try:
            msg = event.message
            chat = await event.get_chat()
            chat_name = getattr(chat, 'title', None) or getattr(chat, 'username', None) or str(chat.id)

            try:
                sender = await event.get_sender()
                sender_name = (
                    getattr(sender, 'first_name', '') or
                    getattr(sender, 'username', '') or
                    str(msg.sender_id)
                )
            except Exception:
                sender_name = str(msg.sender_id)

            await self._process_message(msg, chat, chat_name, sender_name)

        except Exception as e:
            logger.error(f"Erro ao processar mensagem: {e}", exc_info=True)

    # ------------------------------------------------------------------ #
    #  Scan de histórico                                                  #
    # ------------------------------------------------------------------ #

    async def _scan_history(self, limit=None):
        logger.info("=== SCAN HISTÓRICO COMPLETO (SEM LIMITE) ===")

        # Monta lista de entidades a escanear
        if not config.monitor_all and self.monitored_chats:
            targets = await self._resolve_monitored_chats()
        else:
            targets = []
            async for dialog in self.client.iter_dialogs():
                targets.append((dialog.entity, dialog.name or str(dialog.id)))

        total_salvos = 0
        total_msgs = 0

        for idx, (chat, chat_name) in enumerate(targets, 1):
            chat_salvos = 0
            chat_msgs = 0
            print(f"\n{'='*55}")
            print(f"  📂 [{idx}/{len(targets)}] {chat_name}")
            print(f"{'='*55}")

            try:
                async for msg in self.client.iter_messages(chat, limit=limit):
                    chat_msgs += 1
                    total_msgs += 1

                    if chat_msgs % 100 == 0:
                        print(f"  ⏳ {chat_msgs} lidas... ({chat_salvos} salvas)", flush=True)

                    try:
                        if msg.sender_id:
                            sender = await self.client.get_entity(msg.sender_id)
                            sender_name = (
                                getattr(sender, 'first_name', '') or
                                getattr(sender, 'username', '') or
                                str(msg.sender_id)
                            )
                        else:
                            sender_name = chat_name
                    except Exception:
                        sender_name = str(msg.sender_id or "?")

                    salvou = await self._process_message(msg, chat, chat_name, sender_name, skip_filter=True)
                    if salvou:
                        chat_salvos += 1
                        total_salvos += 1

                    await asyncio.sleep(0.02)

            except Exception as e:
                logger.error(f"[SCAN] Erro em {chat_name}: {e}")

            print(f"  ✅ {chat_name}: {chat_msgs:,} lidas, {chat_salvos:,} salvas")

        print(f"\n{'='*55}")
        print(f"  🎉 SCAN CONCLUÍDO!")
        print(f"  Chats processados: {len(targets)}")
        print(f"  Total lidas:       {total_msgs:,}")
        print(f"  Total salvas:      {total_salvos:,}")
        print(f"{'='*55}\n")

    async def _resolve_monitored_chats(self) -> list:
        """Resolve os IDs/nomes da lista para entidades Telegram."""
        targets = []
        me = await self.client.get_me()

        for ref in self.monitored_chats:
            # Saved Messages
            if ref.lower() in ("me", "saved", "saved_messages"):
                targets.append((me, "Saved Messages"))
                continue
            try:
                entity_id = int(ref) if ref.lstrip('-').isdigit() else ref
                entity = await self.client.get_entity(entity_id)
                name = (
                    getattr(entity, 'title', None) or
                    getattr(entity, 'first_name', None) or
                    str(ref)
                )
                targets.append((entity, name))
            except Exception as e:
                logger.error(f"[SCAN] Não encontrou '{ref}': {e}")

        return targets

    # ------------------------------------------------------------------ #
    #  Download de mídia                                                  #
    # ------------------------------------------------------------------ #

    def _hd_disponivel(self) -> bool:
        return config.save_path.exists()

    async def _handle_media(self, msg, chat_id, chat_name, sender_name, date, caption):
        try:
            if not self._hd_disponivel():
                logger.warning(f"[HD OFFLINE] Arquivo ignorado — HD não conectado ({chat_name})")
                return

            media = msg.media
            filename = None
            file_ext = ""

            if isinstance(media, MessageMediaDocument):
                doc = media.document
                size_mb = doc.size / (1024 * 1024)

                if size_mb > config.max_file_size_mb:
                    logger.info(f"[SKIP] Muito grande: {size_mb:.1f}MB — {chat_name}")
                    return

                for attr in doc.attributes:
                    if isinstance(attr, DocumentAttributeFilename):
                        filename = attr.file_name
                        file_ext = Path(filename).suffix.lower()
                        break
                    elif isinstance(attr, DocumentAttributeVideo):
                        file_ext = ".mp4"
                    elif isinstance(attr, DocumentAttributeAudio):
                        file_ext = ".mp3"

                if not filename:
                    filename = f"arquivo_{msg.id}{file_ext or '.bin'}"

            elif isinstance(media, MessageMediaPhoto):
                filename = f"foto_{msg.id}.jpg"
            else:
                return

            context = f"{caption} {filename} {chat_name}"
            cat = best_category(context)

            save_dir = get_save_path(cat, "arquivos")
            save_path = save_dir / filename

            if save_path.exists():
                return

            size_mb = getattr(getattr(media, 'document', None), 'size', 0) / (1024 * 1024)
            logger.info(f"[DOWN][{cat}] {filename} ({size_mb:.1f}MB) — {chat_name}")
            await msg.download_media(file=str(save_path))

            await save_item(msg.id, chat_id, chat_name, sender_name, date, cat, "file", filename, save_path)
            logger.info(f"[SALVO] {save_path}")

        except Exception as e:
            logger.error(f"Erro ao baixar mídia: {e}", exc_info=True)
