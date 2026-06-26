#!/usr/bin/env python3
# ================================================================
# TELEGRAM MULTI‑DOWNLOADER BOT – HACKER EDITION
# Developer: @KD853
# All errors fixed, HD, hacker UI, stats, progress, watermark-ready
# ================================================================

import os
import sys
import logging
import sqlite3
import shutil
import tempfile
import asyncio
import subprocess
from datetime import datetime
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, CallbackQueryHandler, filters, ContextTypes
import yt_dlp

# ------------------- CONFIG -------------------
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"        # Get from @BotFather
OWNER_ID = 123456789                     # Your Telegram user ID (integer)
DEVELOPER_TAG = "@KD853"
MAX_FILE_SIZE = 50 * 1024 * 1024         # Telegram limit 50 MB
FFMPEG_AVAILABLE = shutil.which("ffmpeg") is not None   # Check if installed

# If you want to burn the developer tag as a watermark on video (requires ffmpeg)
WATERMARK_TEXT = f"© {DEVELOPER_TAG}"
WATERMARK_ENABLED = False                # Set True only if ffmpeg is installed

# ------------------- LOGGING -------------------
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.FileHandler("bot.log"), logging.StreamHandler()]
)
logger = logging.getLogger(__name__)

# ------------------- DATABASE -------------------
DB_PATH = "download_stats.db"

def init_db():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        CREATE TABLE IF NOT EXISTS downloads (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            username TEXT,
            display_name TEXT,
            site TEXT,
            file_type TEXT,
            timestamp TEXT
        )
    ''')
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            user_id INTEGER PRIMARY KEY,
            first_seen TEXT,
            last_seen TEXT,
            total_downloads INTEGER DEFAULT 0
        )
    ''')
    conn.commit()
    conn.close()

def log_download(user_id, username, display_name, url, file_type):
    site = "Other"
    if any(x in url.lower() for x in ['youtube', 'youtu.be']): site = "YouTube"
    elif 'facebook' in url.lower() or 'fb.watch' in url.lower(): site = "Facebook"
    elif 'instagram' in url.lower(): site = "Instagram"
    elif 'snapchat' in url.lower(): site = "Snapchat"
    elif 'tiktok' in url.lower(): site = "TikTok"
    elif 'twitter' in url.lower() or 'x.com' in url.lower(): site = "Twitter/X"
    elif 'reddit' in url.lower(): site = "Reddit"

    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute('''
        INSERT INTO downloads (user_id, username, display_name, site, file_type, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    ''', (user_id, username or "unknown", display_name or "unknown", site, file_type, datetime.now().isoformat()))
    c.execute('''
        INSERT INTO users (user_id, first_seen, last_seen, total_downloads)
        VALUES (?, ?, ?, 1)
        ON CONFLICT(user_id) DO UPDATE SET
            last_seen = ?,
            total_downloads = total_downloads + 1
    ''', (user_id, datetime.now().isoformat(), datetime.now().isoformat()))
    conn.commit()
    conn.close()

def get_stats():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    total_dl = c.execute("SELECT COUNT(*) FROM downloads").fetchone()[0]
    unique_users = c.execute("SELECT COUNT(DISTINCT user_id) FROM downloads").fetchone()[0]
    site_counts = c.execute("SELECT site, COUNT(*) FROM downloads GROUP BY site ORDER BY COUNT(*) DESC").fetchall()
    top_users = c.execute('''
        SELECT display_name, username, total_downloads 
        FROM users 
        ORDER BY total_downloads DESC 
        LIMIT 10
    ''').fetchall()
    conn.close()
    return {'total': total_dl, 'unique_users': unique_users, 'sites': site_counts, 'top_users': top_users}

# ------------------- HACKER STYLE HELPERS -------------------
def hacker_format(text, color="green"):
    """Returns a formatted string that looks like a terminal output."""
    # Telegram doesn't support colored text, but we use monospace and symbols
    return f"`{text}`"

def get_hacker_progress(percent):
    """Generates a hacker‑style progress bar."""
    filled = int(percent // 5)
    bar = '█' * filled + '░' * (20 - filled)
    return f"[{bar}] {percent:.1f}%"

def get_hacker_stage(stage):
    """Returns a fake hacking stage message."""
    stages = {
        "init": "> Initializing exploit vectors...",
        "bypass": "> Bypassing security layers...",
        "inject": "> Injecting payload...",
        "download": "> Stealing data stream...",
        "process": "> Processing exfiltrated data...",
        "done": "> Exfiltration complete."
    }
    return stages.get(stage, "> ...")

# ------------------- COMMAND HANDLERS -------------------
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        f"```\n"
        f"   ██████╗ ██████╗  ██████╗ \n"
        f"   ██╔══██╗██╔══██╗██╔═══██╗\n"
        f"   ██████╔╝██████╔╝██║   ██║\n"
        f"   ██╔═══╝ ██╔══██╗██║   ██║\n"
        f"   ██║     ██║  ██║╚██████╔╝\n"
        f"   ╚═╝     ╚═╝  ╚═╝ ╚═════╝ \n"
        f"       MULTI‑DOWNLOADER PRO\n"
        f"       {DEVELOPER_TAG}\n"
        f"```\n"
        f"`> /KD <link>  –  extract media`\n"
        f"`> /stats       –  view usage`\n"
        f"`> /resetstats  –  reset stats (owner)`\n"
        f"`> just paste a link – auto-detect`\n\n"
        f"`Supported: YouTube, Facebook, Instagram, Snapchat (public), TikTok, Twitter, Reddit`"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        f"```\n"
        f"  COMMANDS\n"
        f"  ───────────────\n"
        f"  /KD <link>   Download in HD\n"
        f"  /stats       Download statistics\n"
        f"  /resetstats  Reset all stats (owner only)\n"
        f"  /start       This banner\n"
        f"  /help        This menu\n"
        f"  ───────────────\n"
        f"  Developer: {DEVELOPER_TAG}\n"
        f"```"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    stats = get_stats()
    msg = f"```\n  📊 STATISTICS\n  ───────────────\n"
    msg += f"  Total downloads : {stats['total']}\n"
    msg += f"  Unique users    : {stats['unique_users']}\n\n"
    msg += f"  🌐 By platform:\n"
    if stats['sites']:
        for site, count in stats['sites']:
            msg += f"    {site:<12} : {count}\n"
    else:
        msg += "    (no data yet)\n"
    msg += f"\n  🏆 Top 10 users:\n"
    if stats['top_users']:
        for idx, (name, username, count) in enumerate(stats['top_users'], 1):
            display = name or username or "Anonymous"
            msg += f"    {idx:2}. {display[:15]:<15} : {count}\n"
    else:
        msg += "    (no data yet)\n"
    msg += f"  ───────────────\n  {DEVELOPER_TAG}\n```"
    await update.message.reply_text(msg, parse_mode="Markdown")

async def reset_stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id != OWNER_ID:
        await update.message.reply_text("`❌ ACCESS DENIED.`", parse_mode="Markdown")
        return
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute("DELETE FROM downloads")
    c.execute("DELETE FROM users")
    conn.commit()
    conn.close()
    await update.message.reply_text("`✅ Stats wiped.`", parse_mode="Markdown")

# ------------------- DOWNLOAD ENGINE (with progress and watermark) -------------------
async def download_with_hacker_ui(url: str, quality: str, status_msg, context):
    """
    Downloads media with a hacker‑style progress bar and fake stages.
    Optionally adds watermark if enabled.
    """
    temp_dir = tempfile.mkdtemp()
    final_file_path = None
    title = "video"
    file_size = 0

    progress_data = {'percent': 0}

    def progress_hook(d):
        if d['status'] == 'downloading':
            total = d.get('total_bytes', 1)
            downloaded = d.get('downloaded_bytes', 0)
            percent = (downloaded / total) * 100 if total else 0
            progress_data['percent'] = percent
            # Build hacker progress text
            bar = get_hacker_progress(percent)
            speed = d.get('speed', 0)
            speed_str = f"{speed/1024/1024:.1f} MB/s" if speed else "??"
            eta = d.get('eta', 0)
            eta_str = f"{eta//60}m{eta%60}s" if eta else "??"
            text = (
                f"```\n"
                f"{get_hacker_stage('download')}\n"
                f"{bar}\n"
                f"⚡ {speed_str}  ⏳ {eta_str}\n"
                f"```"
            )
            asyncio.run_coroutine_threadsafe(
                status_msg.edit_text(text, parse_mode="Markdown"),
                context.bot.application.loop
            )
        elif d['status'] == 'finished':
            asyncio.run_coroutine_threadsafe(
                status_msg.edit_text(f"```\n{get_hacker_stage('process')}\n```", parse_mode="Markdown"),
                context.bot.application.loop
            )

    # yt-dlp options
    ydl_opts = {
        'outtmpl': os.path.join(temp_dir, '%(title)s.%(ext)s'),
        'format': quality,
        'noplaylist': True,
        'quiet': True,
        'no_warnings': True,
        'ignoreerrors': True,
        'progress_hooks': [progress_hook],
    }

    try:
        loop = asyncio.get_running_loop()
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = await loop.run_in_executor(None, lambda: ydl.extract_info(url, download=True))
            file_path = ydl.prepare_filename(info)
            title = info.get('title', 'video')
            if not os.path.exists(file_path):
                # find the actual file
                for f in os.listdir(temp_dir):
                    if f.startswith(title) or os.path.getsize(os.path.join(temp_dir, f)) > 0:
                        file_path = os.path.join(temp_dir, f)
                        break
            file_size = os.path.getsize(file_path) if os.path.exists(file_path) else 0
            final_file_path = file_path

            # Optional watermark (if enabled and ffmpeg available)
            if WATERMARK_ENABLED and FFMPEG_AVAILABLE:
                await status_msg.edit_text("```\n> Applying digital signature...\n```", parse_mode="Markdown")
                watermarked_path = os.path.join(temp_dir, f"watermarked_{os.path.basename(file_path)}")
                # Use ffmpeg to draw text
                cmd = [
                    "ffmpeg", "-i", file_path,
                    "-vf", f"drawtext=text='{WATERMARK_TEXT}':fontcolor=white:fontsize=24:x=10:y=10",
                    "-codec:a", "copy",
                    watermarked_path, "-y"
                ]
                proc = await loop.run_in_executor(None, lambda: subprocess.run(cmd, capture_output=True, text=True))
                if os.path.exists(watermarked_path) and os.path.getsize(watermarked_path) > 0:
                    os.remove(file_path)  # remove original
                    final_file_path = watermarked_path
                    file_size = os.path.getsize(final_file_path)
                else:
                    logger.warning("Watermark failed, using original.")

    except yt_dlp.utils.DownloadError as e:
        logger.error(f"yt-dlp error: {e}")
        return None, None, 0, temp_dir
    except Exception as e:
        logger.error(f"Download error: {e}")
        return None, None, 0, temp_dir

    return final_file_path, title, file_size, temp_dir

# ------------------- QUALITY CALLBACK -------------------
async def quality_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    await query.answer()
    quality = query.data
    url = context.user_data.get('pending_url')
    if not url:
        await query.edit_message_text("`⚠️ Link expired. Retry.`", parse_mode="Markdown")
        return

    # Start with hacker banner
    initial_text = f"```\n{get_hacker_stage('init')}\n```"
    await query.edit_message_text(initial_text, parse_mode="Markdown")
    status_msg = await query.message.edit_text(
        f"```\n{get_hacker_stage('bypass')}\n```",
        parse_mode="Markdown"
    )

    # Download with progress
    file_path, title, file_size, temp_dir = await download_with_hacker_ui(url, quality, status_msg, context)

    if not file_path or not os.path.exists(file_path):
        await status_msg.edit_text("`❌ Exploit failed. Link may be private or unsupported.`", parse_mode="Markdown")
        shutil.rmtree(temp_dir, ignore_errors=True)
        return

    if file_size > MAX_FILE_SIZE:
        await status_msg.edit_text(f"`⚠️ File too large ({file_size//(1024*1024)}MB > 50MB limit)`", parse_mode="Markdown")
        shutil.rmtree(temp_dir, ignore_errors=True)
        return

    # Log download
    user = query.from_user
    ext = os.path.splitext(file_path)[1].lower()
    file_type = "video" if ext not in ['.mp3', '.m4a', '.wav', '.aac'] else "audio"
    log_download(user.id, user.username, user.first_name or user.full_name, url, file_type)

    # Send the file with dev tag
    try:
        await status_msg.edit_text(f"```\n{get_hacker_stage('done')}\n```", parse_mode="Markdown")
        if file_type == "audio":
            with open(file_path, 'rb') as f:
                await query.message.reply_audio(
                    audio=f,
                    filename=os.path.basename(file_path),
                    title=title[:60],
                    performer=f"Downloader {DEVELOPER_TAG}"
                )
        else:
            with open(file_path, 'rb') as f:
                await query.message.reply_video(
                    video=f,
                    filename=os.path.basename(file_path),
                    caption=f"🎬 `{title[:80]}`\n👨‍💻 {DEVELOPER_TAG}",
                    parse_mode="Markdown"
                )
        await status_msg.edit_text("`✅ Exfiltration complete. Enjoy.`", parse_mode="Markdown")
    except Exception as e:
        logger.error(f"Send error: {e}")
        await status_msg.edit_text(f"`❌ Upload failed: {str(e)[:80]}`", parse_mode="Markdown")
    finally:
        shutil.rmtree(temp_dir, ignore_errors=True)
        context.user_data.pop('pending_url', None)

# ------------------- KD COMMAND -------------------
async def kd_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        await update.message.reply_text(
            "`Usage: /KD <link>\nExample: /KD https://youtu.be/abc123`",
            parse_mode="Markdown"
        )
        return
    url = args[0].strip()
    if not any(domain in url.lower() for domain in ['youtube', 'youtu.be', 'facebook', 'fb.watch', 'instagram', 'snapchat', 'tiktok', 'twitter', 'x.com', 'reddit']):
        await update.message.reply_text("`❌ Unsupported target.`", parse_mode="Markdown")
        return
    context.user_data['pending_url'] = url
    keyboard = [
        [InlineKeyboardButton("📹 1080p HD", callback_data="bestvideo[height<=1080]+bestaudio")],
        [InlineKeyboardButton("📱 720p", callback_data="bestvideo[height<=720]+bestaudio")],
        [InlineKeyboardButton("🎵 Audio only", callback_data="bestaudio/best")],
        [InlineKeyboardButton("📦 Original quality", callback_data="best")],
    ]
    await update.message.reply_text(
        f"`Target acquired. Select weapon: `",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ------------------- AUTO-DETECT -------------------
async def handle_url(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.message.text.startswith('/'):
        return
    url = update.message.text.strip()
    if not any(domain in url.lower() for domain in ['youtube', 'youtu.be', 'facebook', 'fb.watch', 'instagram', 'snapchat', 'tiktok', 'twitter', 'x.com', 'reddit']):
        await update.message.reply_text("`❌ Unsupported link.`", parse_mode="Markdown")
        return
    context.user_data['pending_url'] = url
    keyboard = [
        [InlineKeyboardButton("📹 1080p HD", callback_data="bestvideo[height<=1080]+bestaudio")],
        [InlineKeyboardButton("📱 720p", callback_data="bestvideo[height<=720]+bestaudio")],
        [InlineKeyboardButton("🎵 Audio only", callback_data="bestaudio/best")],
        [InlineKeyboardButton("📦 Original", callback_data="best")],
    ]
    await update.message.reply_text(
        f"`Auto‑detected target. Choose quality:`",
        parse_mode="Markdown",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

# ------------------- GLOBAL ERROR HANDLER -------------------
async def error_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    logger.error(f"Exception: {context.error}")
    if update and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "`⚠️ Critical error. Dev has been paged.`",
                parse_mode="Markdown"
            )
        except:
            pass

# ------------------- MAIN -------------------
def main():
    init_db()
    app = Application.builder().token(BOT_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("kd", kd_command))
    app.add_handler(CommandHandler("stats", stats_command))
    app.add_handler(CommandHandler("resetstats", reset_stats_command))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_url))

    app.add_handler(CallbackQueryHandler(quality_callback, pattern="bestvideo[height<=1080]+bestaudio"))
    app.add_handler(CallbackQueryHandler(quality_callback, pattern="bestvideo[height<=720]+bestaudio"))
    app.add_handler(CallbackQueryHandler(quality_callback, pattern="bestaudio/best"))
    app.add_handler(CallbackQueryHandler(quality_callback, pattern="best"))

    app.add_error_handler(error_handler)

    print("🔥 HACKER BOT ACTIVATED. Waiting for targets...")
    app.run_polling()

if __name__ == "__main__":
    main()