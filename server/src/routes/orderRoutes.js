import { Router } from "express";
import { OrderController } from "../controllers/orderController.js";
import { asyncHandler } from "../utils/asyncHandler.js";

const router = Router();
const controller = new OrderController();

router.post("/", asyncHandler(controller.create));

export default router;
