# Telegram Language Bot

Python ile yazılmış, SQLite veritabanı kullanan Telegram dil öğrenme botu.

Bot kullanıcıyı Telegram adıyla karşılar, seviye/XP/doğru cevap/günlük seri istatistiklerini tutar ve İngilizce, Almanca, Fransızca, İspanyolca, İtalyanca testleri sunar.

## Özellikler

- `/start` ile kullanıcı kaydı ve ana menü
- `/stats` ile kullanıcı istatistikleri
- `/help` ile komut listesi
- `/cancel` ile devam eden testi bitirme
- 5 dil için test akışı
- Doğru cevapta `10 XP`, yanlış cevapta `2 XP`
- Her `100 XP` sonrası seviye artışı
- SQLite ile kalıcı veri saklama
- Docker Compose ile VPS kurulumu

## Komutlar

- `/start`: Botu başlatır ve dil menüsünü açar.
- `/stats`: Seviye, XP, doğru cevap, toplam cevap, başarı oranı ve günlük seri bilgilerini gösterir.
- `/help`: Yardım mesajını gösterir.
- `/cancel`: Devam eden testi bitirir.

## Dosyalar

- `main.py`: Botun ana kodu.
- `requirements.txt`: Python bağımlılıkları.
- `.env.example`: Ortam değişkenleri için örnek dosya.
- `.gitignore`: GitHub'a gitmemesi gereken dosyalar.
- `.dockerignore`: Docker build içine girmemesi gereken dosyalar.
- `Dockerfile`: Container imajı.
- `docker-compose.yml`: VPS/Docker Compose çalıştırma dosyası.

## Ortam Değişkenleri

`.env` dosyası `main.py` ile aynı klasörde olmalıdır.

```env
BOT_TOKEN=1234567890:AAExampleTokenExampleTokenExampleToken
DATABASE_PATH=language_bot.db
```

`BOT_TOKEN` BotFather'dan alınır. Bu değer gizlidir ve GitHub'a yüklenmemelidir.

`DATABASE_PATH` isteğe bağlıdır. Yerel kullanımda `language_bot.db`, Docker kullanımında compose dosyası tarafından `/data/language_bot.db` olarak ayarlanır.

## Yerel Windows Kurulumu

PowerShell'de proje klasörüne girin:

```powershell
cd "C:\Users\5\OneDrive\Desktop\tg_language_bot"
```

Python sürümünü kontrol edin:

```powershell
python --version
```

Sanal ortam oluşturun:

```powershell
python -m venv .venv
```

Sanal ortamı etkinleştirin:

```powershell
.\.venv\Scripts\Activate.ps1
```

Gerekli paketleri kurun:

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

`.env` dosyasını oluşturun:

```powershell
Copy-Item .env.example .env
notepad .env
```

Bot tokeninizi `.env` içine yazdıktan sonra botu çalıştırın:

```powershell
python main.py
```

## GitHub'a Yükleme

GitHub'a yüklemeden önce şu dosyaların repo içinde olmadığından emin olun:

- `.env`
- `.venv/`
- `venv/`
- `language_bot.db`
- `language_bot.db-shm`
- `language_bot.db-wal`
- `*.log`
- `__pycache__/`

İlk yükleme için örnek komutlar:

```bash
git init
git add .
git commit -m "Prepare Telegram language bot for production"
git branch -M main
git remote add origin https://github.com/KULLANICI_ADI/REPO_ADI.git
git push -u origin main
```

Token yanlışlıkla GitHub'a yüklendiyse BotFather üzerinden hemen yeni token oluşturun.

## VPS Kurulumu: Docker Compose

Ubuntu VPS üzerinde Docker ve Compose kurulu olmalıdır.

Projeyi sunucuya alın:

```bash
git clone https://github.com/KULLANICI_ADI/REPO_ADI.git
cd REPO_ADI
```

`.env` dosyasını oluşturun:

```bash
cp .env.example .env
nano .env
```

`.env` içinde en az şunu doldurun:

```env
BOT_TOKEN=BOTFATHER_TOKENINIZ
```

Container'ı başlatın:

```bash
docker compose up -d --build
```

Logları izleyin:

```bash
docker compose logs -f telegram-bot
```

Botu durdurun:

```bash
docker compose down
```

Veritabanı Docker volume içinde saklanır. Compose dosyasında `bot_data:/data` volume'u kullanılır.

## VPS Kurulumu: systemd Alternatifi

Docker kullanmak istemezseniz Python sanal ortamla çalıştırabilirsiniz.

```bash
git clone https://github.com/KULLANICI_ADI/REPO_ADI.git /opt/tg_language_bot
cd /opt/tg_language_bot
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env
```

Örnek systemd servis dosyası:

```ini
[Unit]
Description=Telegram Language Bot
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
WorkingDirectory=/opt/tg_language_bot
EnvironmentFile=/opt/tg_language_bot/.env
ExecStart=/opt/tg_language_bot/.venv/bin/python /opt/tg_language_bot/main.py
Restart=always
RestartSec=5
User=botuser
Group=botuser

[Install]
WantedBy=multi-user.target
```

Servisi etkinleştirme:

```bash
sudo systemctl daemon-reload
sudo systemctl enable tg-language-bot
sudo systemctl start tg-language-bot
sudo systemctl status tg-language-bot
```

## Yedekleme

SQLite dosyası kullanıcı ilerlemesini tutar.

Yerel kullanımda:

```bash
cp language_bot.db backups/language_bot_$(date +%F).db
```

Docker Compose kullanımında:

```bash
docker compose stop telegram-bot
docker run --rm -v tg_language_bot_bot_data:/data -v "$PWD":/backup alpine cp /data/language_bot.db /backup/language_bot_backup.db
docker compose start telegram-bot
```

## Güvenlik Notları

- `.env` dosyasını GitHub'a yüklemeyin.
- Bot tokeni görünür hale geldiyse BotFather'dan yenileyin.
- VPS'te root yerine ayrı bir kullanıcıyla çalıştırın.
- Docker Compose kullanıyorsanız veritabanını volume içinde tutun.
- Sunucuda sadece gerekli portları açık bırakın. Bu bot polling kullandığı için dışarıdan açık HTTP portuna ihtiyaç duymaz.
- Loglarda token yazılmaması için `httpx` log seviyesi kod içinde `WARNING` yapılmıştır.

## Sorun Giderme

`BOT_TOKEN eksik` hatası:

`.env` dosyasının var olduğunu ve içinde şu satırın doğru doldurulduğunu kontrol edin:

```env
BOT_TOKEN=BOTFATHER_TOKENINIZ
```

`ModuleNotFoundError` hatası:

```bash
pip install -r requirements.txt
```

Bot cevap vermiyor:

- Bot sürecinin çalıştığını kontrol edin.
- Telegram'da doğru bot kullanıcı adını açtığınızdan emin olun.
- Tokeni yenilediyseniz botu yeniden başlatın.
- `docker compose logs -f telegram-bot` veya `journalctl -u tg-language-bot -f` ile logları izleyin.
