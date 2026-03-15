import { ZodError } from "zod";
import { createErrorResponse } from "../utils/apiResponse.js";

export function errorHandlerMiddleware(error, req, res, next) {
  if (res.headersSent) {
    return next(error);
  }

  if (error instanceof ZodError) {
    return res.status(400).json(createErrorResponse("Validation failed", error.flatten()));
  }

  const statusCode = error.statusCode || 500;
  const message = statusCode >= 500 ? "Internal server error" : error.message;

  if (statusCode >= 500) {
    console.error(error);
  }

  return res.status(statusCode).json(createErrorResponse(message, error.details));
}
