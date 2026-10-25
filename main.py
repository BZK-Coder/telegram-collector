#!/usr/bin/env python3
"""
Telegram Interest Collector

Uso:
  python main.py           -> só monitora mensagens novas
  python main.py --scan    -> salva histórico COMPLETO + monitora
  python main.py --stats   -> mostra estatísticas
"""
import asyncio
import logging
import sys
from pathlib import Path

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
    handlers=[
        logging.FileHandler("collector.log", encoding="utf-8"),
        logging.StreamHandler(sys.stdout),
    ],
)
logger = logging.getLogger(__name__)


def check_env():
    env_file = Path(".env")
    if not env_file.exists():
        print("ERRO: Arquivo .env não encontrado. Copie .env.example para .env e configure.")
        sys.exit(1)
    from dotenv import dotenv_values
    env = dotenv_values(".env")
    if not env.get("API_ID") or env.get("API_ID") in ("12345678", "SEU_API_ID_AQUI"):
        print("ERRO: Configure seu API_ID no arquivo .env")
        sys.exit(1)


async def show_stats():
    from storage import init_db, get_stats
    from config import config
    await init_db()
    stats = await get_stats()
    print("\n" + "=" * 50)
    print("📊 ESTATÍSTICAS")
    print("=" * 50)
    total_msg = total_link = total_file = 0
    for cat, data in sorted(stats.items(), key=lambda x: sum(x[1].values()), reverse=True):
        cat_info = config.categories.get(cat, {})
        icone = cat_info.get("icone", "📁")
        nome = cat_info.get("nome", cat)
        print(f"\n{icone} {nome}")
        print(f"   Mensagens: {data['mensagens']:,}")
        print(f"   Links:     {data['links']:,}")
        print(f"   Arquivos:  {data['arquivos']:,}")
        total_msg += data['mensagens']
        total_link += data['links']
        total_file += data['arquivos']
    print(f"\n{'=' * 50}")
    print(f"TOTAL: {total_msg:,} msg | {total_link:,} links | {total_file:,} arquivos")
    print(f"Salvo em: {config.save_path}")
    print("=" * 50 + "\n")


async def main():
    check_env()

    if "--stats" in sys.argv:
        await show_stats()
        return

    scan_history = "--scan" in sys.argv

    from collector import TelegramCollector
    from config import config

    print("\n" + "=" * 60)
    print("🤖 TELEGRAM INTEREST COLLECTOR")
    print("=" * 60)
    print(f"💾 Salvando em: {config.save_path}")
    print(f"📂 Categorias:  {', '.join(config.categories.keys())}")
    print(f"📏 Tamanho max: {config.max_file_size_mb}MB por arquivo")
    if scan_history:
        print("📜 Modo: HISTÓRICO COMPLETO + tempo real")
    else:
        print("📡 Modo: Só mensagens novas (use --scan para histórico)")
    print("=" * 60)

    collector = TelegramCollector()
    await collector.start(scan_history=scan_history)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n[PARADO] Coletor encerrado. Até mais!")
