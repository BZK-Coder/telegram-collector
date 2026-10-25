# 📥 Telegram Collector

Bot Python para monitorar e baixar automaticamente arquivos de grupos e canais do Telegram, com categorização inteligente por tipo de conteúdo.

![Preview](https://img.shields.io/badge/Status-Ativo-green) ![License](https://img.shields.io/badge/Licen%C3%A7a-MIT-blue) ![Language](https://img.shields.io/badge/Stack-Python%203-blue)

---

## 🎯 O que faz

- Monitora grupos e canais do Telegram em tempo real
- Baixa arquivos automaticamente (vídeos, docs, imagens, etc.)
- Categoriza por tipo usando palavras-chave configuráveis
- Filtra por tamanho máximo de arquivo
- Log de tudo que foi coletado

---

## ⚙️ Instalação

```bash
# Instalar dependências
pip install -r requirements.txt

# Configurar credenciais
cp .env.example .env
# Editar .env com suas credenciais do Telegram
```

### Obter credenciais

1. Acesse [my.telegram.org/apps](https://my.telegram.org/apps)
2. Crie um app e copie `API_ID` e `API_HASH`
3. Cole no `.env`

---

## 🚀 Como usar

```bash
# Configurar chats monitorados
python listar_chats.py  # lista seus grupos/canais

# Rodar
python main.py
```

Ou duplo-clique em `rodar.bat` no Windows.

---

## ⚙️ Configuração (`.env`)

| Variável | Descrição | Padrão |
|---|---|---|
| `API_ID` | ID do app Telegram | obrigatório |
| `API_HASH` | Hash do app Telegram | obrigatório |
| `PHONE` | Seu número (+55...) | obrigatório |
| `SAVE_PATH` | Pasta destino dos arquivos | `D:/TelegramSaved` |
| `MAX_FILE_SIZE_MB` | Tamanho máximo por arquivo | `500` |
| `MONITOR_ALL` | Monitorar todos os chats | `true` |

---

## 📂 Estrutura

```
TelegramCollector/
├── main.py           # Ponto de entrada
├── collector.py      # Lógica de coleta
├── categorizer.py    # Categorização de arquivos
├── storage.py        # Gerenciamento de armazenamento
├── config.py         # Configurações (lê do .env)
├── categories.json   # Regras de categorização
├── listar_chats.py   # Utilitário para listar chats
├── requirements.txt  # Dependências
├── rodar.bat         # Iniciar no Windows
└── setup.bat         # Configurar no Windows
```

---

## 📄 Licença

MIT — use livremente.

---

Feito com ☕ no Brasil 🇧🇷
