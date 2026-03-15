import { createSuccessResponse } from "../utils/apiResponse.js";

export function healthController(req, res) {
  res.json(
    createSuccessResponse({
      status: "ok",
      timestamp: new Date().toISOString(),
    }),
  );
}
