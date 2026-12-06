// Tạo Express app: middleware chung → routes → xử lý lỗi.
// Tách khỏi server.js để test có thể dùng app mà không cần mở cổng.
const express = require('express');
const { isDbConnected } = require('./config/db');
const { notFound, errorHandler } = require('./middlewares/error');
const { apiLimiter } = require('./middlewares/rateLimit');
const swaggerUi = require('swagger-ui-express');

const app = express();

// Bản demo chạy sau Tailscale Funnel (1 proxy) → lấy IP thật của người dùng từ X-Forwarded-For cho rate limit
app.set('trust proxy', 1);
app.use(express.json());

// Healthcheck cho Docker (HLD §7.3). Không nằm dưới /api/v1.
app.get('/health', (req, res) => {
  // #swagger.tags = ['Health']
  // #swagger.security = []
  const dbUp = isDbConnected();
  res.status(dbUp ? 200 : 503).json({ data: { status: dbUp ? 'ok' : 'error', db: dbUp ? 'up' : 'down' } });
});

// Tài liệu API: http://localhost:3000/api/docs (sinh lại bằng npm run swagger)
app.use('/api/docs', swaggerUi.serve, swaggerUi.setup(require('./config/swagger.json')));

// Routes nghiệp vụ — mỗi nhóm một file trong routes/
app.use('/api/v1', apiLimiter);
app.use('/api/v1/auth', require('./routes/auth.routes'));
app.use('/api/v1/me', require('./routes/me.routes'));

app.use(notFound);
app.use(errorHandler);

module.exports = app;
