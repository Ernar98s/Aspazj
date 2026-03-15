import { Router } from "express";
import { ProductController } from "../controllers/productController.js";
import { asyncHandler } from "../utils/asyncHandler.js";

const router = Router();
const controller = new ProductController();

router.get("/", asyncHandler(controller.list));
router.get("/:id", asyncHandler(controller.getById));

export default router;
