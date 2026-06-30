import requests
from datetime import datetime
from telegram.ext import Updater, CommandHandler, CallbackContext

BOT_TOKEN = "你的Bot Token"
CHAT_ID = "你的Telegram Chat ID"

COINS = ["bitcoin", "ethereum", "monero"]
API_URL = "https://api.coingecko.com/api/v3/simple/price"

# 当前任务引用（用于取消旧任务）
current_job = None

def get_prices():
    params = {
        "ids": ",".join(COINS),
        "vs_currencies": "usd,cny"
    }
    response = requests.get(API_URL, params=params)
    return response.json()

def format_prices(prices):
    symbol_map = {
        "bitcoin": "BTC",
        "ethereum": "ETH",
        "monero": "XMR"
    }

    lines = []
    for coin, info in prices.items():
        symbol = symbol_map.get(coin, coin.upper())
        usd = info["usd"]
        cny = info["cny"]
        lines.append(f"{symbol}: ${usd} / ¥{cny}")

    lines.append(f"更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    return "\n".join(lines)

def send_prices(context: CallbackContext):
    prices = get_prices()
    msg = format_prices(prices)
    context.bot.send_message(chat_id=CHAT_ID, text=msg)

def start(update, context):
    update.message.reply_text("机器人已启动，可使用 /mode30 或 /mode60 切换模式")

def set_mode(update, context, minutes):
    global current_job

    # 取消旧任务
    if current_job is not None:
        current_job.schedule_removal()

    # 创建新任务
    current_job = context.job_queue.run_repeating(
        send_prices,
        interval=minutes * 60,
        first=5
    )

    update.message.reply_text(f"已切换到 {minutes} 分钟模式")

def mode30(update, context):
    set_mode(update, context, 30)

def mode60(update, context):
    set_mode(update, context, 60)

def main():
    updater = Updater(BOT_TOKEN, use_context=True)
    dp = updater.dispatcher

    dp.add_handler(CommandHandler("start", start))
    dp.add_handler(CommandHandler("mode30", mode30))
    dp.add_handler(CommandHandler("mode60", mode60))

    updater.start_polling()
    updater.idle()

if __name__ == "__main__":
    main()

