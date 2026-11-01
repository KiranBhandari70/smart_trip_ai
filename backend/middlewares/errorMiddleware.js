const errorHandler = (err, req, res, next) => {
  let statusCode = Number.isInteger(err?.statusCode) ? err.statusCode : 500;
  let message = err?.message || 'The request could not be completed.';

  if (err?.name === 'ValidationError') {
    statusCode = 400;
  } else if (err?.name === 'CastError') {
    statusCode = 400;
    message = 'Invalid resource identifier.';
  } else if (err?.code === 11000) {
    statusCode = 400;
    message = 'Duplicate field value entered.';
  }

  res.status(statusCode).json({
    success: false,
    message: statusCode >= 500 && !Number.isInteger(err?.statusCode)
      ? 'The request could not be completed.'
      : message,
  });
};

export default errorHandler;
