import { env } from "../config/env.js";

function escapeHtml(value) {
  return String(value)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}

export class TelegramService {
  async sendOrderNotification(order, orderItems) {
    if (!env.TELEGRAM_BOT_TOKEN || !env.TELEGRAM_CHAT_ID) {
      return {
        sent: false,
        reason: "Telegram credentials are not configured",
      };
    }

    const message = this.buildOrderMessage(order, orderItems);
    const response = await fetch(
      `https://api.telegram.org/bot${env.TELEGRAM_BOT_TOKEN}/sendMessage`,
      {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          chat_id: env.TELEGRAM_CHAT_ID,
          text: message,
          parse_mode: "HTML",
        }),
      },
    );

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Telegram API error: ${response.status} ${errorText}`);
    }

    return {
      sent: true,
    };
  }

  buildOrderMessage(order, orderItems) {
    const createdAt = new Date(order.createdAt).toLocaleString("ru-RU", {
      dateStyle: "short",
      timeStyle: "short",
    });

    const itemsText = orderItems
      .map((item, index) => {
        return [
          `${index + 1}. ${escapeHtml(item.titleSnapshot)}`,
          `Кол-во: ${item.quantity}`,
          `Цена: ${Number(item.priceSnapshot).toFixed(2)}`,
        ].join(" | ");
      })
      .join("\n");

    return [
      "<b>Новый заказ</b>",
      "",
      `<b>Имя:</b> ${escapeHtml(order.customerName)}`,
      `<b>Телефон:</b> ${escapeHtml(order.phone)}`,
      `<b>Адрес:</b> ${escapeHtml(order.address || "-")}`,
      `<b>Комментарий:</b> ${escapeHtml(order.comment || "-")}`,
      "",
      "<b>Товары:</b>",
      itemsText,
      "",
      `<b>Итого:</b> ${Number(order.totalAmount).toFixed(2)}`,
      `<b>Дата:</b> ${escapeHtml(createdAt)}`,
    ].join("\n");
  }
}
