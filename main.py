import logging
import os
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date, timedelta
from pathlib import Path

from dotenv import load_dotenv
from telegram import ReplyKeyboardMarkup, Update
from telegram.ext import Application, CommandHandler, ContextTypes, MessageHandler, filters

load_dotenv()

BOT_TOKEN = os.getenv("BOT_TOKEN")
BASE_DIR = Path(__file__).resolve().parent
DB_PATH = Path(os.getenv("DATABASE_PATH", BASE_DIR / "language_bot.db"))

XP_CORRECT = 10
XP_WRONG = 2
XP_PER_LEVEL = 100

LANGUAGES = {
    "İngilizce": [
        {
            "question": "'Apple' kelimesinin Türkçesi nedir?",
            "options": ["Elma", "Armut", "Muz", "Portakal"],
            "answer": "Elma",
        },
        {
            "question": "'Good morning' ne demektir?",
            "options": ["Günaydın", "İyi geceler", "Hoşça kal", "Teşekkürler"],
            "answer": "Günaydın",
        },
        {
            "question": "'Book' kelimesinin Türkçesi nedir?",
            "options": ["Kitap", "Kalem", "Defter", "Masa"],
            "answer": "Kitap",
        },
        {
            "question": "'I am happy' cümlesi ne demektir?",
            "options": ["Mutluyum", "Yorgunum", "Açım", "Hazırım"],
            "answer": "Mutluyum",
        },
        {
            "question": "'Water' kelimesinin Türkçesi nedir?",
            "options": ["Su", "Süt", "Çay", "Kahve"],
            "answer": "Su",
        },
    ],
    "Almanca": [
        {
            "question": "'Hallo' kelimesinin Türkçesi nedir?",
            "options": ["Merhaba", "Güle güle", "Lütfen", "Evet"],
            "answer": "Merhaba",
        },
        {
            "question": "'Danke' ne demektir?",
            "options": ["Teşekkürler", "Hayır", "Nasılsın", "Günaydın"],
            "answer": "Teşekkürler",
        },
        {
            "question": "'Buch' kelimesinin Türkçesi nedir?",
            "options": ["Kitap", "Ev", "Okul", "Araba"],
            "answer": "Kitap",
        },
        {
            "question": "'Guten Abend' ne demektir?",
            "options": ["İyi akşamlar", "İyi sabahlar", "Hoşça kal", "Görüşürüz"],
            "answer": "İyi akşamlar",
        },
        {
            "question": "'Wasser' kelimesinin Türkçesi nedir?",
            "options": ["Su", "Ekmek", "Elma", "Süt"],
            "answer": "Su",
        },
    ],
    "Fransızca": [
        {
            "question": "'Bonjour' ne demektir?",
            "options": ["Merhaba", "Hoşça kal", "Lütfen", "Evet"],
            "answer": "Merhaba",
        },
        {
            "question": "'Merci' kelimesinin Türkçesi nedir?",
            "options": ["Teşekkürler", "Hayır", "Su", "Bugün"],
            "answer": "Teşekkürler",
        },
        {
            "question": "'Livre' kelimesinin Türkçesi nedir?",
            "options": ["Kitap", "Kalem", "Çanta", "Kapı"],
            "answer": "Kitap",
        },
        {
            "question": "'Bonne nuit' ne demektir?",
            "options": ["İyi geceler", "Günaydın", "İyi akşamlar", "Merhaba"],
            "answer": "İyi geceler",
        },
        {
            "question": "'Eau' kelimesinin Türkçesi nedir?",
            "options": ["Su", "Çay", "Süt", "Meyve"],
            "answer": "Su",
        },
    ],
    "İspanyolca": [
        {
            "question": "'Hola' ne demektir?",
            "options": ["Merhaba", "Hoşça kal", "Evet", "Hayır"],
            "answer": "Merhaba",
        },
        {
            "question": "'Gracias' kelimesinin Türkçesi nedir?",
            "options": ["Teşekkürler", "Lütfen", "Günaydın", "Nerede"],
            "answer": "Teşekkürler",
        },
        {
            "question": "'Libro' kelimesinin Türkçesi nedir?",
            "options": ["Kitap", "Okul", "Ev", "Elma"],
            "answer": "Kitap",
        },
        {
            "question": "'Buenas noches' ne demektir?",
            "options": ["İyi geceler", "Günaydın", "Hoş geldin", "Görüşürüz"],
            "answer": "İyi geceler",
        },
        {
            "question": "'Agua' kelimesinin Türkçesi nedir?",
            "options": ["Su", "Ekmek", "Peynir", "Kahve"],
            "answer": "Su",
        },
    ],
    "İtalyanca": [
        {
            "question": "'Ciao' ne demektir?",
            "options": ["Merhaba", "Teşekkürler", "Hayır", "Lütfen"],
            "answer": "Merhaba",
        },
        {
            "question": "'Grazie' kelimesinin Türkçesi nedir?",
            "options": ["Teşekkürler", "Günaydın", "Kitap", "Su"],
            "answer": "Teşekkürler",
        },
        {
            "question": "'Libro' kelimesinin Türkçesi nedir?",
            "options": ["Kitap", "Elma", "Ev", "Masa"],
            "answer": "Kitap",
        },
        {
            "question": "'Buona notte' ne demektir?",
            "options": ["İyi geceler", "İyi günler", "Merhaba", "Görüşürüz"],
            "answer": "İyi geceler",
        },
        {
            "question": "'Acqua' kelimesinin Türkçesi nedir?",
            "options": ["Su", "Çay", "Süt", "Ekmek"],
            "answer": "Su",
        },
    ],
}

MAIN_KEYBOARD = ReplyKeyboardMarkup(
    [
        ["İngilizce", "Almanca"],
        ["Fransızca", "İspanyolca"],
        ["İtalyanca"],
        ["İstatistikler"],
    ],
    resize_keyboard=True,
    one_time_keyboard=False,
    input_field_placeholder="Bir dil seç",
)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO,
)
logger = logging.getLogger(__name__)
logging.getLogger("httpx").setLevel(logging.WARNING)


@contextmanager
def db_connect() -> Iterator[sqlite3.Connection]:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DB_PATH, timeout=30)
    connection.row_factory = sqlite3.Row
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        connection.execute("PRAGMA busy_timeout = 30000")
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def init_db() -> None:
    with db_connect() as connection:
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                telegram_id INTEGER PRIMARY KEY,
                display_name TEXT NOT NULL,
                xp INTEGER NOT NULL DEFAULT 0,
                level INTEGER NOT NULL DEFAULT 1,
                correct_answers INTEGER NOT NULL DEFAULT 0,
                total_answers INTEGER NOT NULL DEFAULT 0,
                daily_streak INTEGER NOT NULL DEFAULT 0,
                last_active_date TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE IF NOT EXISTS sessions (
                telegram_id INTEGER PRIMARY KEY,
                language TEXT NOT NULL,
                question_index INTEGER NOT NULL DEFAULT 0,
                correct_in_session INTEGER NOT NULL DEFAULT 0,
                FOREIGN KEY (telegram_id) REFERENCES users (telegram_id)
            )
            """
        )


def calculate_level(xp: int) -> int:
    return (xp // XP_PER_LEVEL) + 1


def get_telegram_name(update: Update) -> str:
    user = update.effective_user
    if not user:
        return "arkadaşım"

    if user.first_name:
        full_name = user.first_name
        if user.last_name:
            full_name += f" {user.last_name}"
        return full_name

    if user.username:
        return f"@{user.username}"

    return "arkadaşım"


def upsert_user(update: Update) -> sqlite3.Row:
    user = update.effective_user
    if not user:
        raise RuntimeError("Telegram kullanıcısı bulunamadı.")

    display_name = get_telegram_name(update)
    today = date.today()
    yesterday = today - timedelta(days=1)

    with db_connect() as connection:
        existing = connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (user.id,),
        ).fetchone()

        if existing:
            last_active = existing["last_active_date"]
            daily_streak = existing["daily_streak"]
            if last_active == today.isoformat():
                new_streak = daily_streak
            elif last_active == yesterday.isoformat():
                new_streak = daily_streak + 1
            else:
                new_streak = 1

            connection.execute(
                """
                UPDATE users
                SET display_name = ?, daily_streak = ?, last_active_date = ?
                WHERE telegram_id = ?
                """,
                (display_name, new_streak, today.isoformat(), user.id),
            )
        else:
            connection.execute(
                """
                INSERT INTO users (
                    telegram_id, display_name, xp, level, correct_answers,
                    total_answers, daily_streak, last_active_date
                )
                VALUES (?, ?, 0, 1, 0, 0, 1, ?)
                """,
                (user.id, display_name, today.isoformat()),
            )

        saved_user = connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (user.id,),
        ).fetchone()
        if not saved_user:
            raise RuntimeError("Kullanıcı veritabanına kaydedilemedi.")
        return saved_user


def get_user(telegram_id: int) -> sqlite3.Row:
    with db_connect() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ).fetchone()
        if not user:
            raise RuntimeError("Kullanıcı veritabanında bulunamadı.")
        return user


def update_answer_stats(telegram_id: int, is_correct: bool) -> sqlite3.Row:
    xp_gain = XP_CORRECT if is_correct else XP_WRONG

    with db_connect() as connection:
        user = connection.execute(
            "SELECT * FROM users WHERE telegram_id = ?",
            (telegram_id,),
        ).fetchone()
        if not user:
            raise RuntimeError("Kullanıcı veritabanında bulunamadı.")

        new_xp = user["xp"] + xp_gain
        new_level = calculate_level(new_xp)
        new_correct = user["correct_answers"] + (1 if is_correct else 0)
        new_total = user["total_answers"] + 1

        connection.execute(
            """
            UPDATE users
            SET xp = ?, level = ?, correct_answers = ?, total_answers = ?
            WHERE telegram_id = ?
            """,
            (new_xp, new_level, new_correct, new_total, telegram_id),
        )

    return get_user(telegram_id)


def get_session(telegram_id: int) -> sqlite3.Row | None:
    with db_connect() as connection:
        return connection.execute(
            "SELECT * FROM sessions WHERE telegram_id = ?",
            (telegram_id,),
        ).fetchone()


def set_session(telegram_id: int, language: str, question_index: int = 0, correct_in_session: int = 0) -> None:
    with db_connect() as connection:
        connection.execute(
            """
            INSERT INTO sessions (telegram_id, language, question_index, correct_in_session)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(telegram_id) DO UPDATE SET
                language = excluded.language,
                question_index = excluded.question_index,
                correct_in_session = excluded.correct_in_session
            """,
            (telegram_id, language, question_index, correct_in_session),
        )


def update_session_progress(telegram_id: int, question_index: int, correct_in_session: int) -> None:
    with db_connect() as connection:
        connection.execute(
            """
            UPDATE sessions
            SET question_index = ?, correct_in_session = ?
            WHERE telegram_id = ?
            """,
            (question_index, correct_in_session, telegram_id),
        )


def clear_session(telegram_id: int) -> None:
    with db_connect() as connection:
        connection.execute("DELETE FROM sessions WHERE telegram_id = ?", (telegram_id,))


def format_stats(user: sqlite3.Row) -> str:
    total = user["total_answers"]
    correct = user["correct_answers"]
    accuracy = round((correct / total) * 100) if total else 0

    return (
        f"Senin İstatistiklerin:\n"
        f"Seviye: {user['level']}\n"
        f"Toplam XP: {user['xp']}\n"
        f"Doğru Cevap: {correct}\n"
        f"Toplam Cevap: {total}\n"
        f"Başarı Oranı: %{accuracy}\n"
        f"Günlük Seri: {user['daily_streak']} gün"
    )


def question_keyboard(options: list[str]) -> ReplyKeyboardMarkup:
    rows = [[option] for option in options]
    rows.append(["İstatistikler", "Testi bitir"])
    return ReplyKeyboardMarkup(rows, resize_keyboard=True, one_time_keyboard=False)


def build_start_message(user: sqlite3.Row) -> str:
    return (
        f"Dil Dünyasına Hoş Geldin, {user['display_name']}!\n\n"
        "Bu bot sana İngilizce, Almanca, Fransızca, İspanyolca ve İtalyanca "
        "kelimeleri kısa testlerle çalıştırır.\n\n"
        f"{format_stats(user)}\n\n"
        "Başlamak için bir dil seç."
    )


async def send_question(update: Update, language: str, question_index: int) -> None:
    question = LANGUAGES[language][question_index]
    total = len(LANGUAGES[language])
    text = (
        f"{language} Testi\n"
        f"Soru {question_index + 1}/{total}\n\n"
        f"{question['question']}"
    )
    await update.message.reply_text(text, reply_markup=question_keyboard(question["options"]))


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = upsert_user(update)
    clear_session(user["telegram_id"])
    await update.message.reply_text(build_start_message(user), reply_markup=MAIN_KEYBOARD)


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(
        "Komutlar:\n"
        "/start - Botu başlatır ve dil menüsünü açar.\n"
        "/stats - Seviye, XP, doğru cevap ve günlük seri istatistiklerini gösterir.\n"
        "/help - Yardım mesajını gösterir.\n"
        "/cancel - Devam eden testi bitirir.\n\n"
        "Test başlatmak için klavyeden bir dil seç.",
        reply_markup=MAIN_KEYBOARD,
    )


async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = upsert_user(update)
    await update.message.reply_text(format_stats(user), reply_markup=MAIN_KEYBOARD)


async def cancel_command(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user = upsert_user(update)
    clear_session(user["telegram_id"])
    await update.message.reply_text("Devam eden test bitirildi. Yeni test için bir dil seç.", reply_markup=MAIN_KEYBOARD)


async def start_language_test(update: Update, language: str) -> None:
    user = upsert_user(update)
    set_session(user["telegram_id"], language)
    await update.message.reply_text(f"{language} testi başladı. Her doğru cevap +{XP_CORRECT} XP kazandırır.")
    await send_question(update, language, 0)


async def finish_test(update: Update, telegram_id: int, language: str, correct_in_session: int) -> None:
    clear_session(telegram_id)
    user = get_user(telegram_id)
    total = len(LANGUAGES[language])
    await update.message.reply_text(
        f"{language} testi bitti.\n"
        f"Bu testte doğru cevap: {correct_in_session}/{total}\n\n"
        f"{format_stats(user)}",
        reply_markup=MAIN_KEYBOARD,
    )


async def handle_answer(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.effective_user:
        return

    text = update.message.text.strip()
    user = upsert_user(update)

    if text == "İstatistikler":
        await update.message.reply_text(format_stats(user), reply_markup=MAIN_KEYBOARD)
        return

    if text in LANGUAGES:
        await start_language_test(update, text)
        return

    session = get_session(user["telegram_id"])
    if not session:
        await update.message.reply_text(
            "Test başlatmak için klavyeden bir dil seç.",
            reply_markup=MAIN_KEYBOARD,
        )
        return

    language = session["language"]
    question_index = session["question_index"]
    correct_in_session = session["correct_in_session"]

    if text == "Testi bitir":
        await finish_test(update, user["telegram_id"], language, correct_in_session)
        return

    question = LANGUAGES[language][question_index]
    correct_answer = question["answer"]
    if text not in question["options"]:
        await update.message.reply_text(
            "Lütfen klavyedeki cevap seçeneklerinden birini seç.",
            reply_markup=question_keyboard(question["options"]),
        )
        return

    is_correct = text == correct_answer

    updated_user = update_answer_stats(user["telegram_id"], is_correct)
    if is_correct:
        correct_in_session += 1
        result_text = f"Doğru! +{XP_CORRECT} XP kazandın."
    else:
        result_text = f"Yanlış. Doğru cevap: {correct_answer}\n+{XP_WRONG} XP kazandın."

    next_index = question_index + 1
    if next_index >= len(LANGUAGES[language]):
        clear_session(user["telegram_id"])
        await update.message.reply_text(
            f"{result_text}\n\n"
            f"{language} testi tamamlandı.\n"
            f"Bu testte doğru cevap: {correct_in_session}/{len(LANGUAGES[language])}\n\n"
            f"{format_stats(updated_user)}",
            reply_markup=MAIN_KEYBOARD,
        )
        return

    update_session_progress(user["telegram_id"], next_index, correct_in_session)
    await update.message.reply_text(result_text)
    await send_question(update, language, next_index)


async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    logger.exception("Unhandled bot error", exc_info=context.error)


def main() -> None:
    if not BOT_TOKEN or BOT_TOKEN == "PASTE_YOUR_TELEGRAM_BOT_TOKEN_HERE":
        raise RuntimeError("BOT_TOKEN eksik. .env dosyasi olusturup BOT_TOKEN=tokeniniz satirini ekleyin.")

    init_db()

    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("stats", stats_command))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("cancel", cancel_command))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_answer))
    application.add_error_handler(error_handler)

    application.run_polling(allowed_updates=Update.ALL_TYPES)


if __name__ == "__main__":
    main()
