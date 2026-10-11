const errorHandler = (err, req, res, next) => {
  const statusCode = Number.isInteger(err.statusCode) ? err.statusCode : 500;
  res.status(statusCode).json({
    success: false,
    message: statusCode >= 500 ? 'The request could not be completed.' : err.message,
  });
};

export default errorHandler;
