// Chống spam (LLD §2.2): đăng ký 5 lần / IP / giờ; API chung 300 lần / IP / phút.
const rateLimit = require('express-rate-limit');
const { AppError } = require('../utils/errors');

function limiter(windowMs, limit) {
  return rateLimit({
    windowMs,
    limit,
    handler: (req, res, next) => next(new AppError('RATE_LIMITED')),
    skip: () => process.env.NODE_ENV === 'test', // Jest tự đặt NODE_ENV=test
  });
}

const registerLimiter = limiter(60 * 60 * 1000, 5);
const apiLimiter = limiter(60 * 1000, 300);

module.exports = { registerLimiter, apiLimiter };
