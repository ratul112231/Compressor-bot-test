import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application, CommandHandler, MessageHandler, filters, 
    ContextTypes, CallbackQueryHandler
)
from telegram.error import TelegramError
import os
import subprocess
import asyncio
from pathlib import Path
import json
from datetime import datetime

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)
logger = logging.getLogger(name)

# ==================== কনফিগারেশন ====================
BOT_TOKEN = "আপনার_বট_টোকেন_এখানে_দিন"
ADMIN_ID = আপনার_টেলিগ্রাম_আইডি  # সংখ্যায়
REQUIRED_CHANNEL_ID = -1001234567890  # চ্যানেল আইডি
REQUIRED_CHANNEL_USERNAME = "YourChannelUsername"  # @ ছাড়া

# ডিরেক্টরি তৈরি করুন
Path("downloads").mkdir(exist_ok=True)
Path("compressed").mkdir(exist_ok=True)

# কম্প্রেশন প্রিসেট
COMPRESSION_PRESETS = {
    "480p": {
        "video_codec": "libx264",
        "video_bitrate": "500k",
        "resolution": "854:480",
        "audio_bitrate": "64k",
        "preset": "medium"
    },
    "720p": {
        "video_codec": "libx264",
        "video_bitrate": "1500k",
        "resolution": "1280:720",
        "audio_bitrate": "128k",
        "preset": "medium"
    },
    "1080p": {
        "video_codec": "libx264",
        "video_bitrate": "3000k",
        "resolution": "1920:1080",
        "audio_bitrate": "192k",
        "preset": "medium"
    },
    "high_quality": {
        "video_codec": "libx264",
        "video_bitrate": "5000k",
        "resolution": "1920:1080",
        "audio_bitrate": "256k",
        "preset": "slow"
    }
}

# ==================== ইউটিলিটি ফাংশন ====================

def load_json(filepath):
    if os.path.exists(filepath):
        with open(filepath, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}

def save_json(filepath, data):
    with open(filepath, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def cleanup_file(filepath):
    try:
        if os.path.exists(filepath):
            os.remove(filepath)
    except:
        pass

async def check_subscription(context: ContextTypes.DEFAULT_TYPE, user_id: int) -> bool:
    try:
        member = await context.bot.get_chat_member(REQUIRED_CHANNEL_ID, user_id)
        return member.status in ['member', 'administrator', 'creator']
    except:
        return False

def format_bytes(size):
    for unit in ['B', 'KB', 'MB', 'GB']:
        if size < 1024:
            return f"{size:.2f} {unit}"
        size /= 1024
    return f"{size:.2f} TB"

async def compress_video(input_path: str, output_path: str, preset: str) -> bool:
    try:
        if preset not in COMPRESSION_PRESETS:
            preset = "720p"
        
        config = COMPRESSION_PRESETS[preset]
        
        cmd = [
            'ffmpeg',
            '-i', input_path,
            '-c:v', config['video_codec'],
            '-b:v', config['video_bitrate'],
            '-s', config['resolution'],
            '-preset', config['preset'],
            '-c:a', 'aac',
            '-b:a', config['audio_bitrate'],
            '-y',
            output_path
        ]
        
        process = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )
        
        await asyncio.wait_for(process.communicate(), timeout=3600)
        return process.returncode == 0
    except:
        return False

# ==================== কমান্ড হ্যান্ডলার ====================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    username = update.effective_user.username or "User"
    
    # ইউজার ডাটা সেভ করুন
users = load_json("users.json")
    if str(user_id) not in users:
        users[str(user_id)] = {
            "username": username,
            "joined": datetime.now().isoformat(),
            "videos": 0,
            "saved": 0
        }
        save_json("users.json", users)
    
    # সাবস্ক্রিপশন চেক করুন
    is_subscribed = await check_subscription(context, user_id)
    
    if not is_subscribed:
        keyboard = [[InlineKeyboardButton("📢 চ্যানেল যোগ দিন", url=f"https://t.me/{REQUIRED_CHANNEL_USERNAME}")]]
        await update.message.reply_text(
            "🔒 প্রথমে চ্যানেল সাবস্ক্রাইব করুন।\nপরে /start দিন।",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )
        return
    
    keyboard = [
        [InlineKeyboardButton("📹 ভিডিও কম্প্রেস করুন", callback_data="compress")],
        [InlineKeyboardButton("⚙️ কোয়ালিটি বেছে নিন", callback_data="quality"),
         InlineKeyboardButton("ℹ️ তথ্য", callback_data="info")]
    ]
    
    if user_id == ADMIN_ID:
        keyboard.append([InlineKeyboardButton("👨‍💼 অ্যাডমিন", callback_data="admin")])
    
    await update.message.reply_text(
        "👋 *স্বাগতম ভিডিও কম্প্রেসার বটে!*\n\n"
        "✨ *ফিচার:*\n"
        "• 480p, 720p, 1080p, High Quality\n"
        "• উচ্চ মানের অডিও\n"
        "• দ্রুত প্রসেসিং\n"
        "• নিরাপদ এবং গোপনীয়\n\n"
        "🎬 এখন ভিডিও পাঠান!",
        reply_markup=InlineKeyboardMarkup(keyboard),
        parse_mode='Markdown'
    )

async def button(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    
    is_subscribed = await check_subscription(context, user_id)
    if not is_subscribed:
        await query.answer("❌ চ্যানেল সাবস্ক্রাইব করুন!", show_alert=True)
        return
    
    if query.data == "compress":
        await query.edit_message_text(
            "📹 এখন ভিডিও পাঠান।\n\n"
            "ফরম্যাট: MP4, MKV, AVI, MOV ইত্যাদি"
        )
        context.user_data['action'] = 'video'
    
    elif query.data == "quality":
        keyboard = [
            [InlineKeyboardButton("480p", callback_data="q_480"),
             InlineKeyboardButton("720p", callback_data="q_720")],
            [InlineKeyboardButton("1080p", callback_data="q_1080"),
             InlineKeyboardButton("High Quality", callback_data="q_high")],
            [InlineKeyboardButton("⬅️ ফিরে যান", callback_data="back")]
        ]
        await query.edit_message_text(
            "⚙️ *কোয়ালিটি বেছে নিন:*",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'
        )
    
    elif query.data.startswith("q_"):
        presets = {"q_480": "480p", "q_720": "720p", "q_1080": "1080p", "q_high": "high_quality"}
        context.user_data['preset'] = presets[query.data]
        await query.answer(f"✅ কোয়ালিটি: {presets[query.data]}")
    
    elif query.data == "info":
        await query.edit_message_text(
            "ℹ️ *বট তথ্য*\n\n"
            "এই বট ভিডিও কম্প্রেস করে।\n\n"
            "পরামর্শ: 720p সবচেয়ে ভালো।",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ ফিরে যান", callback_data="back")]]),
            parse_mode='Markdown'
        )
    
    elif query.data == "admin" and user_id == ADMIN_ID:
        users = load_json("users.json")
        keyboard = [
            [InlineKeyboardButton("📢 সবাইকে বার্তা পাঠান", callback_data="broadcast")],
            [InlineKeyboardButton("📊 স্ট্যাটিস্টিক্স", callback_data="stats")],
            [InlineKeyboardButton("⬅️ ফিরে যান", callback_data="back")]
        ]
        await query.edit_message_text(
            f"👨‍💼 *অ্যাডমিন প্যানেল*\n\n"
            f"মোট ইউজার: {len(users)}",
            reply_markup=InlineKeyboardMarkup(keyboard),
            parse_mode='Markdown'

)
    
    elif query.data == "broadcast" and user_id == ADMIN_ID:
        await query.edit_message_text("📢 বার্তা লিখুন এবং পাঠান:")
        context.user_data['action'] = 'broadcast'
    
    elif query.data == "stats" and user_id == ADMIN_ID:
        users = load_json("users.json")
        total_vids = sum(u.get('videos', 0) for u in users.values())
        total_saved = sum(u.get('saved', 0) for u in users.values())
        
        await query.edit_message_text(
            f"📊 *স্ট্যাটিস্টিক্স*\n\n"
            f"ইউজার: {len(users)}\n"
            f"ভিডিও কম্প্রেস: {total_vids}\n"
            f"সাইজ সাশ্রয়: {format_bytes(total_saved)}",
            reply_markup=InlineKeyboardMarkup([[InlineKeyboardButton("⬅️ ফিরে যান", callback_data="admin")]]),
            parse_mode='Markdown'
        )
    
    elif query.data == "back":
        await start(update, context)
    
    await query.answer()

async def handle_video(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if context.user_data.get('action') != 'video':
        return
    
    is_subscribed = await check_subscription(context, user_id)
    if not is_subscribed:
        await update.message.reply_text("❌ চ্যানেল সাবস্ক্রাইব করুন!")
        return
    
    video = update.message.video
    preset = context.user_data.get('preset', '720p')
    
    status = await update.message.reply_text("⏳ ডাউনলোড করা হচ্ছে...")
    
    try:
        file_info = await context.bot.get_file(video.file_id)
        input_file = f"downloads/video_{user_id}_{int(datetime.now().timestamp())}.mp4"
        await file_info.download_to_drive(input_file)
        
        original_size = os.path.getsize(input_file)
        
        await status.edit_text(f"🔄 কম্প্রেস করা হচ্ছে ({preset})...")
        
        output_file = f"compressed/video_{user_id}_{int(datetime.now().timestamp())}.mp4"
        success = await compress_video(input_file, output_file, preset)
        
        if not success:
            await status.edit_text("❌ ব্যর্থ হয়েছে!")
            cleanup_file(input_file)
            return
        
        compressed_size = os.path.getsize(output_file)
        saved = original_size - compressed_size
        percent = (saved / original_size * 100) if original_size > 0 else 0
        
        # আপডেট করুন
        users = load_json("users.json")
        if str(user_id) in users:
            users[str(user_id)]['videos'] += 1
            users[str(user_id)]['saved'] += saved
            save_json("users.json", users)
        
        await status.edit_text("📤 পাঠানো হচ্ছে...")
        
        with open(output_file, 'rb') as f:
            await update.message.reply_video(
                video=f,
                caption=(
                    f"✅ *সম্পূর্ণ!*\n\n"
                    f"📊 পরিসংখ্যান:\n"
                    f"• আগে: {format_bytes(original_size)}\n"
                    f"• পরে: {format_bytes(compressed_size)}\n"
                    f"• সাশ্রয়: {format_bytes(saved)} ({percent:.1f}%)\n"
                    f"• কোয়ালিটি: {preset}"
                ),
                parse_mode='Markdown'
            )
        
        await status.delete()
        context.user_data['action'] = None
        
    except Exception as e:
        await status.edit_text(f"❌ ত্রুটি: {str(e)}")
    
    finally:
        cleanup_file(input_file) if 'input_file' in locals() else None

async def handle_broadcast(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    
    if user_id != ADMIN_ID or context.user_data.get('action') != 'broadcast':
        return
    
    msg = update.message.text
    users = load_json("users.json")
    
    status = await update.message.reply_text(f"📤 {len(users)} জনকে পাঠানো হচ্ছে...")

sent = 0
    for uid in users:
        try:
            await context.bot.send_message(
                chat_id=int(uid),
                text=f"📢 *নতুন বার্তা*\n\n{msg}",
                parse_mode='Markdown'
            )
            sent += 1
            await asyncio.sleep(0.05)
        except:
            pass
    
    await status.edit_text(f"✅ {sent} জনকে পাঠানো হয়েছে!")
    context.user_data['action'] = None

async def help_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🆘 *সাহায্য*\n\n"
        "1. /start দিয়ে শুরু করুন\n"
        "2. ভিডিও পাঠান\n"
        "3. কোয়ালিটি বেছে নিন\n"
        "4. তৈরি হয়েছে!\n\n"
        "সমস্যা? অ্যাডমিনকে জানান।",
        parse_mode='Markdown'
    )

async def error(update, context):
    logger.error(msg="Exception:", exc_info=context.error)

# ==================== মেইন ====================

def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_cmd))
    app.add_handler(CallbackQueryHandler(button))
    app.add_handler(MessageHandler(filters.VIDEO, handle_video))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_broadcast))
    app.add_error_handler(error)
    
    logger.info("🤖 বট চালু হচ্ছে...")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if name == 'main':
    main()
