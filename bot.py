from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler
)
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
import sqlite3
from datetime import date
import time

# ================= CONFIG =================
TOKEN = "8208942839:AAGIQL5S_G4TdSL6XWW51m1iAnI0FHRUBro"
ADMIN = 7623596678
DAILY_LIMIT = 3
COOLDOWN = 120  # detik

APK_URL = "https://www.mediafire.com/file/kud4813477cyq56/Br+Mods.apk/file"
CREDIT_URL = "https://t.me/RizzXit"
CHANNEL_URL = "https://t.me/+BMwsyEGS188wODll"

# =========================================

db = sqlite3.connect("db.db", check_same_thread=False)
c = db.cursor()

# ================= DATABASE =================
c.execute("CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY)")
c.execute("CREATE TABLE IF NOT EXISTS keys(k TEXT)")
c.execute("""
CREATE TABLE IF NOT EXISTS usage(
    id INTEGER PRIMARY KEY,
    last TEXT,
    count INTEGER,
    last_time INTEGER
)
""")
db.commit()
# ===========================================

def get_key_from_db():
    r = c.execute("SELECT k FROM keys LIMIT 1").fetchone()
    if r:
        c.execute("DELETE FROM keys WHERE k=?", (r[0],))
        db.commit()
        return r[0]
    return None

def can_get_key(uid):
    today = str(date.today())
    now = int(time.time())

    r = c.execute(
        "SELECT last, count, last_time FROM usage WHERE id=?",
        (uid,)
    ).fetchone()

    if not r:
        return True, None

    last, count, last_time = r

    # reset harian
    if last != today:
        return True, None

    # limit harian
    if count >= DAILY_LIMIT:
        return False, "limit"

    # cooldown
    if last_time and now - last_time < COOLDOWN:
        return False, COOLDOWN - (now - last_time)

    return True, None

def mark_used(uid):
    today = str(date.today())
    now = int(time.time())

    r = c.execute(
        "SELECT last, count FROM usage WHERE id=?",
        (uid,)
    ).fetchone()

    if not r or r[0] != today:
        c.execute(
            "INSERT OR REPLACE INTO usage(id,last,count,last_time) VALUES(?,?,?,?)",
            (uid, today, 1, now)
        )
    else:
        c.execute(
            "UPDATE usage SET count=count+1, last_time=? WHERE id=?",
            (now, uid)
        )
    db.commit()

# ================= START =================
async def start(update, ctx):
    keyboard = [
        [InlineKeyboardButton("🔑 Get Key", callback_data="getkey")],
        [InlineKeyboardButton("📥 Download APK", url=APK_URL)],
        [InlineKeyboardButton("📢 Channel Telegram", url=CHANNEL_URL)],
        [InlineKeyboardButton("👤 Credit", url=CREDIT_URL)]
    ]

    await update.message.reply_text(
        """━━━━━━━━━━━━━━━━
🔐 *KEY LOGIN SYSTEM*
━━━━━━━━━━━━━━━━

Silakan pilih menu di bawah 👇
""",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode="Markdown"
    )

# ================= BUTTON =================
async def button(update, ctx):
    q = update.callback_query
    await q.answer()
    uid = q.from_user.id

    if q.data == "getkey":

        # 👑 ADMIN
        if uid == ADMIN:
            key = get_key_from_db()

        # ✅ USER AKSES
        elif c.execute(
            "SELECT id FROM users WHERE id=?",
            (uid,)
        ).fetchone():
            key = get_key_from_db()

        # 👤 USER BIASA
        else:
            allowed, info = can_get_key(uid)

            if not allowed:
                if info == "limit":
                    await q.message.reply_text(
                        """⛔ *BATAS HARIAN*

Limit *3 key / hari*
telah tercapai.
""",
                        parse_mode="Markdown"
                    )
                else:
                    await q.message.reply_text(
                        f"""⏳ *COOLDOWN AKTIF*

Tunggu *{info} detik*
sebelum ambil key lagi.
""",
                        parse_mode="Markdown"
                    )
                return

            key = get_key_from_db()
            mark_used(uid)

        if not key:
            await q.message.reply_text(
                """❌ *KEY HABIS*

Hubungi admin untuk
request key baru.
""",
                parse_mode="Markdown"
            )
            return

        await q.message.reply_text(
            f"""━━━━━━━━━━━━━━━━
🔐 *KEY LOGIN APK*
━━━━━━━━━━━━━━━━

🔑 *Key Anda:*
`{key}`

⏳ *Limit:* 3x / Hari
⏱️ *Cooldown:* 120 Detik / 2 menit
⚠️ *Jangan dibagikan*

━━━━━━━━━━━━━━━━
""",
            parse_mode="Markdown"
        )

# ================= ADMIN =================
async def addid(update, ctx):
    if update.effective_user.id != ADMIN:
        return
    uid = int(ctx.args[0])
    c.execute("INSERT OR IGNORE INTO users VALUES(?)", (uid,))
    db.commit()
    await update.message.reply_text("✅ Akses ditambahkan")

async def delid(update, ctx):
    if update.effective_user.id != ADMIN:
        return
    uid = int(ctx.args[0])
    c.execute("DELETE FROM users WHERE id=?", (uid,))
    c.execute("DELETE FROM usage WHERE id=?", (uid,))
    db.commit()
    await update.message.reply_text("🗑️ Akses dihapus")

async def addkey(update, ctx):
    if update.effective_user.id != ADMIN:
        return
    key = ctx.args[0]
    c.execute("INSERT INTO keys VALUES(?)", (key,))
    db.commit()
    await update.message.reply_text("✅ Key ditambahkan")

async def listkey(update, ctx):
    if update.effective_user.id != ADMIN:
        return
    rows = c.execute("SELECT k FROM keys").fetchall()
    total = len(rows)
    if total == 0:
        await update.message.reply_text("❌ Tidak ada key")
        return
    text = "\n".join([f"- `{r[0]}`" for r in rows])
    await update.message.reply_text(
        f"📦 *DAFTAR KEY*\n\n{text}\n\n📊 *Total:* {total}",
        parse_mode="Markdown"
    )

async def listakses(update, ctx):
    if update.effective_user.id != ADMIN:
        return
    rows = c.execute("SELECT id FROM users").fetchall()
    total = len(rows)
    if total == 0:
        await update.message.reply_text("❌ Tidak ada akses")
        return
    text = "\n".join([f"- `{r[0]}`" for r in rows])
    await update.message.reply_text(
        f"👥 *DAFTAR AKSES*\n\n{text}\n\n📊 *Total:* {total}",
        parse_mode="Markdown"
    )

# ================= RUN =================
app = ApplicationBuilder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("addid", addid))
app.add_handler(CommandHandler("delid", delid))
app.add_handler(CommandHandler("addkey", addkey))
app.add_handler(CommandHandler("listkey", listkey))
app.add_handler(CommandHandler("listakses", listakses))
app.add_handler(CallbackQueryHandler(button))
app.run_polling()