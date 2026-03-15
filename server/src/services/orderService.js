import { z } from "zod";
import { OrderRepository } from "../repositories/orderRepository.js";
import { ProductService } from "./productService.js";
import { TelegramService } from "./telegramService.js";

const createOrderSchema = z.object({
  customerName: z.string().trim().min(2, "Name is required"),
  phone: z.string().trim().min(5, "Phone is required"),
  address: z.string().trim().optional().or(z.literal("")),
  comment: z.string().trim().optional().or(z.literal("")),
  items: z
    .array(
      z.object({
        productId: z.coerce.number().int().positive(),
        quantity: z.coerce.number().int().positive(),
      }),
    )
    .min(1, "Cart must not be empty"),
});

const orderRepository = new OrderRepository();
const productService = new ProductService();
const telegramService = new TelegramService();

export class OrderService {
  async createOrder(payload) {
    const validated = createOrderSchema.parse(payload);
    const productIds = [...new Set(validated.items.map((item) => item.productId))];
    const products = await productService.getProductsForOrder(productIds);

    if (products.length !== productIds.length) {
      const error = new Error("Some products were not found");
      error.statusCode = 400;
      throw error;
    }

    const productMap = new Map(products.map((product) => [product.id, product]));
    const orderItems = validated.items.map((item) => {
      const product = productMap.get(item.productId);

      if (product.stock <= 0) {
        const error = new Error(`Product "${product.title}" is out of stock`);
        error.statusCode = 400;
        throw error;
      }

      return {
        productId: product.id,
        titleSnapshot: product.title,
        priceSnapshot: product.price,
        quantity: item.quantity,
      };
    });

    const totalAmount = orderItems.reduce((sum, item) => {
      return sum + Number(item.priceSnapshot) * item.quantity;
    }, 0);

    const order = await orderRepository.createOrderWithItems(
      {
        customerName: validated.customerName,
        phone: validated.phone,
        address: validated.address || null,
        comment: validated.comment || null,
        totalAmount,
        telegramSent: false,
      },
      orderItems,
    );

    let telegramWarning = null;

    try {
      const telegramResult = await telegramService.sendOrderNotification(order, order.items);

      if (telegramResult.sent) {
        await orderRepository.updateTelegramStatus(order.id, true);
        order.telegramSent = true;
      } else {
        telegramWarning = "Order saved, but Telegram notification was not sent.";
      }
    } catch (error) {
      console.error("Failed to send Telegram notification:", error.message);
      telegramWarning = "Order saved, but Telegram notification was not sent.";
    }

    return {
      order: {
        ...order,
        totalAmount: Number(order.totalAmount),
        items: order.items.map((item) => ({
          ...item,
          priceSnapshot: Number(item.priceSnapshot),
        })),
      },
      warning: telegramWarning,
    };
  }
}
