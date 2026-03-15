import cors from "cors";
import express from "express";
import { env } from "./config/env.js";
import categoryRoutes from "./routes/categoryRoutes.js";
import healthRoutes from "./routes/healthRoutes.js";
import orderRoutes from "./routes/orderRoutes.js";
import productRoutes from "./routes/productRoutes.js";
import { errorHandlerMiddleware } from "./middleware/errorHandler.js";
import { notFoundMiddleware } from "./middleware/notFound.js";

export function createApp() {
  const app = express();

  app.use(
    cors({
      origin: env.CLIENT_URL,
    }),
  );
  app.use(express.json());

  app.use("/api/health", healthRoutes);
  app.use("/api/products", productRoutes);
  app.use("/api/categories", categoryRoutes);
  app.use("/api/orders", orderRoutes);

  app.use(notFoundMiddleware);
  app.use(errorHandlerMiddleware);

  return app;
}
