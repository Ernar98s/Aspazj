import { createErrorResponse } from "../utils/apiResponse.js";

export function notFoundMiddleware(req, res) {
  res.status(404).json(createErrorResponse(`Route ${req.method} ${req.originalUrl} not found`));
}
