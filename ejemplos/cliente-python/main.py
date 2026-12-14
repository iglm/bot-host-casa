#!/usr/bin/env python3
"""Bot de ejemplo para clientes (echo). El token llega por entorno, nunca en codigo."""
import os

import telebot

bot = telebot.TeleBot(os.environ["TELEGRAM_BOT_TOKEN"])


@bot.message_handler(func=lambda m: True)
def echo(m):
    bot.reply_to(m, "ejemplo-ok: " + (m.text or ""))


if __name__ == "__main__":
    print("bot de ejemplo corriendo", flush=True)
    bot.infinity_polling()
