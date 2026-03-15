import { prisma } from "../lib/prisma.js";

export class OrderRepository {
  async createOrderWithItems(orderData, items) {
    return prisma.order.create({
      data: {
        ...orderData,
        items: {
          create: items,
        },
      },
      include: {
        items: true,
      },
    });
  }

  async updateTelegramStatus(orderId, telegramSent) {
    return prisma.order.update({
      where: { id: orderId },
      data: { telegramSent },
    });
  }
}
