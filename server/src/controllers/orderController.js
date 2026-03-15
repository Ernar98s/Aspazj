import { OrderService } from "../services/orderService.js";
import { createSuccessResponse } from "../utils/apiResponse.js";

const orderService = new OrderService();

export class OrderController {
  async create(req, res) {
    const result = await orderService.createOrder(req.body);
    const response = createSuccessResponse(result.order, result.warning ? { warning: result.warning } : undefined);
    res.status(201).json(response);
  }
}
