export function createErrorResponse(message, details = undefined) {
  return {
    success: false,
    error: {
      message,
      details,
    },
  };
}

export function createSuccessResponse(data, meta = undefined) {
  return {
    success: true,
    data,
    meta,
  };
}
