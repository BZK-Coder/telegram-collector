import os
import json
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

class Config:
    def __init__(self):
        self.api_id = int(os.getenv("API_ID", "0"))
        self.api_hash = os.getenv("API_HASH", "")
        self.phone = os.getenv("PHONE", "")
        self.save_path = Path(os.getenv("SAVE_PATH", "D:/TelegramSaved"))
        self.session_name = os.getenv("SESSION_NAME", "meu_coletor")
        self.max_file_size_mb = int(os.getenv("MAX_FILE_SIZE_MB", "500"))
        self.monitor_all = os.getenv("MONITOR_ALL", "true").lower() == "true"

        categories_file = Path(__file__).parent / "categories.json"
        with open(categories_file, "r", encoding="utf-8") as f:
            self.categories = json.load(f)

        # Criar estrutura de diretórios
        for cat_key in self.categories:
            (self.save_path / cat_key / "arquivos").mkdir(parents=True, exist_ok=True)
        (self.save_path / "outros" / "arquivos").mkdir(parents=True, exist_ok=True)

    def get_monitored_chats(self):
        chats_file = Path(__file__).parent / "monitored_chats.txt"
        if not chats_file.exists():
            return []
        lines = chats_file.read_text(encoding="utf-8").splitlines()
        result = []
        for line in lines:
            line = line.split("#")[0].strip()  # remove comentários inline
            if line:
                result.append(line)
        return result

config = Config()
