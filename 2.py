import asyncio
import logging
from datetime import datetime
import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes

# 启用日志
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

BOT_TOKEN = "你的Bot Token"
CHAT_ID = "你的Telegram Chat ID"

COINS = ["bitcoin", "ethereum", "monero"]
API_URL = "https://coingecko.com"

# 全局控制变量
# interval_minutes: 当前发送间隔（分钟）。如果为 None 则不发送。
interval_minutes = None


def get_prices():
    params = {"ids": ",".join(COINS), "vs_currencies": "usd,cny"}
    try:
        response = requests.get(API_URL, params=params, timeout=10)
        return response.json()
    except Exception as e:
        logging.error(f"获取价格失败: {e}")
        return None


def format_prices(prices):
    if not prices:
        return "无法获取当前价格，请稍后再试。"

    symbol_map = {"bitcoin": "BTC", "ethereum": "ETH", "monero": "XMR"}
    lines = []
    for coin, info in prices.items():
        symbol = symbol_map.get(coin, coin.upper())
        usd = info.get("usd", "N/A")
        cny = info.get("cny", "N/A")
        lines.append(f"{symbol}: ${usd} / ¥{cny}")

    lines.append(f"更新时间：{datetime.now().strftime('%Y-%m-%d %H:%M')}")
    return "\n".join(lines)


# 自定义异步循环函数，代替 JobQueue
async def price_loop(application: Application):
    global interval_minutes
    # 稍微等机器人启动完毕再开始
    await asyncio.sleep(5)

    while True:
        if interval_minutes is not None:
            # 1. 执行发送
            prices = get_prices()
            msg = format_prices(prices)
            try:
                await application.bot.send_message(chat_id=CHAT_ID, text=msg)
                logging.info(f"成功发送价格报告，当前模式: {interval_minutes}分钟")
            except Exception as e:
                logging.error(f"消息发送失败: {e}")

            # 2. 等待设定的分钟数（每 1 秒检查一次全局变量是否改变，保证切换模式能立刻生效）
            current_interval = interval_minutes
            for _ in range(current_interval * 60):
                if interval_minutes != current_interval:
                    break  # 如果中途用户切换了时间，立刻跳出等待，进入下一个循环
                await asyncio.sleep(1)
        else:
            # 如果还未选择模式，每秒检查一次
            await asyncio.sleep(1)


# 指令回调
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "机器人已启动，可使用 /mode30 或 /mode60 开启并切换模式"
    )


async def mode30(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global interval_minutes
    interval_minutes = 30
    await update.message.reply_text("已切换到 30 分钟模式，将在 5 秒内发送第一次报告。")


async def mode60(update: Update, context: ContextTypes.DEFAULT_TYPE):
    global interval_minutes
    interval_minutes = 60
    await update.message.reply_text("已切换到 60 分钟模式，将在 5 秒内发送第一次报告。")


def main():
    # 1. 构建 Application
    application = Application.builder().token(BOT_TOKEN).build()

    # 2. 注册指令
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("mode30", mode30))
    application.add_handler(CommandHandler("mode60", mode60))

    # 3. 将我们自己写的异步定时任务塞进事件循环中
    loop = asyncio.get_event_loop()
    loop.create_task(price_loop(application))

    # 4. 正常启动机器人
    application.run_polling()


if __name__ == "__main__":
    main()
