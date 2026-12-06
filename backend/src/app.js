// Tạo Express app: middleware chung → routes → xử lý lỗi.
// Tách khỏi server.js để test có thể dùng app mà không cần mở cổng.
const express = require('express');
const { isDbConnected } = require('./config/db');
const { notFound, errorHandler } = require('./middlewares/error');

const app = express();

app.use(express.json());

// Healthcheck cho Docker (HLD §7.3). Không nằm dưới /api/v1.
app.get('/health', (req, res) => {
  const dbUp = isDbConnected();
  res.status(dbUp ? 200 : 503).json({ data: { status: dbUp ? 'ok' : 'error', db: dbUp ? 'up' : 'down' } });
});

// Routes nghiệp vụ gắn ở đây, ví dụ:
//   app.use('/api/v1/auth', require('./routes/auth.routes'));

app.use(notFound);
app.use(errorHandler);

module.exports = app;
