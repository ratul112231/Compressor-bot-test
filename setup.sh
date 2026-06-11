#!/bin/bash

echo "🤖 ভিডিও কম্প্রেসার বট সেটআপ শুরু..."

# Python ইনস্টল চেক
if ! command -v python3 &> /dev/null; then
    echo "❌ Python3 ইনস্টল করুন"
    exit 1
fi

# FFmpeg ইনস্টল
echo "📦 FFmpeg ইনস্টল করছি..."
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    sudo apt-get update
    sudo apt-get install -y ffmpeg
elif [[ "$OSTYPE" == "darwin"* ]]; then
    brew install ffmpeg
fi

# Python প্যাকেজ ইনস্টল
echo "📦 Python প্যাকেজ ইনস্টল করছি..."
pip3 install -r requirements.txt

# ডিরেক্টরি তৈরি করুন
mkdir -p downloads compressed

echo "✅ সেটআপ সম্পন্ন!"
echo ""
echo "পরবর্তী ধাপ:"
echo "1. main.py ফাইল খুলুন"
echo "2. BOT_TOKEN এবং ADMIN_ID পরিবর্তন করুন"
echo "3. REQUIRED_CHANNEL_ID এবং REQUIRED_CHANNEL_USERNAME সেট করুন"
echo "4. এই কমান্ড দিয়ে বট চালান: python3 main.py"
