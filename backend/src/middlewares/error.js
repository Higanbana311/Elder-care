const { AppError, ERRORS } = require('../utils/errors');

// Không route nào khớp → 404
function notFound(req, res, next) {
  next(new AppError('NOT_FOUND'));
}

// Middleware lỗi duy nhất: đổi mọi lỗi thành envelope { error: { code, message, details } } (api-spec §1.3).
// Express 5 tự chuyển lỗi của hàm async tới đây, controller không cần try/catch.
function errorHandler(err, req, res, next) {
  if (err instanceof AppError) {
    return res.status(err.status).json({
      error: { code: err.code, message: err.message, details: err.details },
    });
  }

  // Body JSON gửi lên bị sai cú pháp
  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({
      error: { code: 'VALIDATION_ERROR', message: 'Body JSON không hợp lệ' },
    });
  }

  // Lỗi không lường trước: ghi log để sửa, trả câu chung cho người dùng
  console.error(err);
  res.status(500).json({
    error: { code: 'INTERNAL_ERROR', message: ERRORS.INTERNAL_ERROR.message },
  });
}

module.exports = { notFound, errorHandler };
