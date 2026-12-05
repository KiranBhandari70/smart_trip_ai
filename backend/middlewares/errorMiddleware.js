// Centralized Express error-handling middleware for the Smart Trip AI backend.
// Any error passed to next(error) in controllers arrives here and is converted into a clean JSON response.

// Inspects the thrown error object, picks the right HTTP status code, and returns a safe error message to the client.
const errorHandler = (err, req, res, next) => {
  // Use a custom integer statusCode if attached to the error, or default to 500 Internal Server Error.
  let statusCode = Number.isInteger(err?.statusCode) ? err.statusCode : 500;
  let message = err?.message || 'The request could not be completed.';

  // Translate common Mongoose validation, invalid ObjectId cast, and duplicate-key errors into HTTP 400 Bad Request.
  if (err?.name === 'ValidationError') {
    statusCode = 400;
  } else if (err?.name === 'CastError') {
    statusCode = 400;
    message = 'Invalid resource identifier.';
  } else if (err?.code === 11000) {
    statusCode = 400;
    message = 'Duplicate field value entered.';
  }

  // Send the JSON error payload while hiding raw internal server error messages for unexpected 500 crashes.
  res.status(statusCode).json({
    success: false,
    message: statusCode >= 500 && !Number.isInteger(err?.statusCode)
      ? 'The request could not be completed.'
      : message,
  });
};

export default errorHandler;
