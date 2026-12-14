// Bot de ejemplo para clientes (echo). El token llega por entorno, nunca en codigo.
const { Telegraf } = require('telegraf');

const bot = new Telegraf(process.env.TELEGRAM_BOT_TOKEN);
bot.on('text', (ctx) => ctx.reply('ejemplo-ok: ' + ctx.message.text));
bot.launch();
console.log('bot de ejemplo corriendo');
