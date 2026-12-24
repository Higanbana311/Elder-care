// Tạo Express app: chống spam → routes → xử lý lỗi.
// Tách khỏi server.js để test có thể dùng app mà không cần mở cổng.
const { Readable, pipeline } = require('stream');
const express = require('express');
const rateLimit = require('express-rate-limit');
const swaggerUi = require('swagger-ui-express');
const env = require('./config/env');
const { isDbConnected } = require('./config/db');
const { AppError, ERRORS } = require('./utils/errors');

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

// Chống spam (LLD §2.2): API chung 300 lần / IP / phút; đăng ký 5 lần / IP / giờ; gắn máy NCT 10 lần / IP / phút. Jest tự đặt NODE_ENV=test → bỏ qua.
function limiter(windowMs, limit) {
  return rateLimit({
    windowMs,
    limit,
    handler: (req, res, next) => next(new AppError('RATE_LIMITED')),
    skip: () => process.env.NODE_ENV === 'test',
  });
}
app.use('/api/v1', limiter(60 * 1000, 300));
app.use('/api/v1/auth/register', limiter(60 * 60 * 1000, 5));
app.use('/api/v1/auth/forgot-password', limiter(60 * 60 * 1000, 5)); // #108 quên mật khẩu: 5 lần / IP / giờ
app.use('/api/v1/device/pair', limiter(60 * 1000, 10));
// NFR-15: đăng nhập 10 / phút / IP (CFG-10 đã khóa theo tài khoản; cái này chặn dò nhiều SĐT từ một máy)
app.use('/api/v1/auth/login', limiter(60 * 1000, 10));

// Routes nghiệp vụ — mỗi nhóm một file trong routes/
app.use('/api/v1/auth', require('./routes/auth.routes'));
app.use('/api/v1/me', require('./routes/me.routes'));
app.use('/api/v1/elders', require('./routes/elders.routes'));
app.use('/api/v1/device', require('./routes/device.routes'));
app.use('/api/v1/medical-records', require('./routes/medicalRecords.routes'));
app.use('/api/v1/cameras', require('./routes/cameras.routes'));
app.use('/api/v1/admin', require('./routes/admin.routes'));
app.use('/api/v1/incidents', require('./routes/incidents.routes'));
app.use('/api/v1/monitor', require('./routes/monitor.routes'));
app.use('/api/v1/wearable-checks', require('./routes/wearableChecks.routes')); // nhân viên cập nhật vòng "Chờ kiểm tra"
app.use('/api/v1/internal', require('./routes/internal.routes'));
app.use('/api/v1/responder', require('./routes/responder.routes'));
app.use('/api/v1/missions', require('./routes/missions.routes'));
app.use('/api/v1/notifications', require('./routes/notifications.routes'));
// #54 NV hiện trường đang Rảnh (một API lẻ nên khai thẳng ở đây)
app.get('/api/v1/responders/available', /* #swagger.tags = ['Missions'] */ require('./controllers/missions.controller').listAvailable);
app.use('/api/v1/packages', require('./routes/packages.routes'));
app.use('/api/v1/payments', require('./routes/payments.routes'));
app.use('/api/v1/medications', require('./routes/medications.routes'));
app.use('/api/v1/support-tickets', require('./routes/supportTickets.routes'));
app.use('/api/v1/vouchers', require('./routes/vouchers.routes'));

// Không route nào khớp → 404
// Xem camera Imou trực tiếp (FR-41): backend chuyển tiếp HLS của cloud Imou, không cần MediaMTX (imouLive.service).
// Token = vé xem 5 phút (header "Authorization: Bearer" hoặc ?token), đúng camera.
function imouLiveCamera(req, res) {
  const auth = req.headers.authorization || '';
  const token = auth.startsWith('Bearer ') ? auth.slice(7) : String(req.query.token || '');
  const ok = require('./services/cameras.service').liveAuth({ action: 'read', path: req.params.cam, token });
  if (!ok) {
    res.status(401).end();
    return null;
  }
  return { id: req.params.cam.slice('cam_'.length), token };
}
app.get('/live/imou/:cam/index.m3u8', async (req, res) => {
  const cam = imouLiveCamera(req, res);
  if (!cam) return;
  try {
    const text = await require('./services/imouLive.service').playlist(cam.id, cam.token);
    if (text === null) return res.status(404).end();
    res.set('content-type', 'application/vnd.apple.mpegurl').set('cache-control', 'no-cache').send(text);
  } catch (err) {
    console.error('Xem camera Imou:', err.message);
    res.status(502).end();
  }
});
app.get('/live/imou/:cam/seg', async (req, res) => {
  if (!imouLiveCamera(req, res)) return;
  try {
    await require('./services/imouLive.service').pipeSegment(req.query.u, res);
  } catch {
    if (!res.headersSent) res.status(502).end();
  }
});

// Xem camera trực tiếp (FR-41): chuyển /live/* sang máy chủ HLS của MediaMTX để app / CMS chỉ cần một địa chỉ (cả khi dev
// và qua Tailscale Funnel). Giữ nguyên ?token và header Authorization — MediaMTX tự kiểm qua #80.
app.get('/live/*splat', async (req, res) => {
  if (!env.MEDIAMTX_HLS) return res.status(503).end();
  const ctrl = new AbortController();
  res.on('close', () => ctrl.abort()); // người xem đóng → huỷ kết nối tới MediaMTX
  try {
    const upstream = await fetch(env.MEDIAMTX_HLS + req.originalUrl.slice('/live'.length), {
      headers: req.headers.authorization ? { authorization: req.headers.authorization } : {},
      signal: ctrl.signal,
    });
    res.status(upstream.status);
    for (const h of ['content-type', 'cache-control']) if (upstream.headers.get(h)) res.set(h, upstream.headers.get(h));
    if (!upstream.body) return res.end();
    // pipeline: luồng đứt giữa chừng chỉ đóng yêu cầu này, không làm sập backend
    pipeline(Readable.fromWeb(upstream.body), res, (err) => {
      if (err) ctrl.abort();
    });
  } catch {
    if (!res.headersSent) res.status(502).end();
  }
});

app.use((req, res, next) => next(new AppError('NOT_FOUND')));

// Xử lý lỗi duy nhất: service throw AppError → envelope { error: { code, message, details } } (api-spec §1.3).
// Express 5 tự chuyển lỗi của hàm async tới đây, controller không cần try/catch.
app.use((err, req, res, next) => {
  if (err instanceof AppError) {
    return res.status(err.status).json({ error: { code: err.code, message: err.message, details: err.details } });
  }
  // Body JSON gửi lên bị sai cú pháp
  if (err.type === 'entity.parse.failed') {
    return res.status(400).json({ error: { code: 'VALIDATION_ERROR', message: 'Body JSON không hợp lệ' } });
  }
  // Tệp gửi lên quá 5 MB hoặc sai tên ô (multer)
  if (err.name === 'MulterError') {
    const message = err.code === 'LIMIT_FILE_SIZE' ? 'Tệp phải là JPG, PNG hoặc PDF và không quá 5 MB' : 'Tệp gửi lên không hợp lệ';
    return res.status(400).json({ error: { code: 'VALIDATION_ERROR', message: ERRORS.VALIDATION_ERROR.message, details: [{ field: err.field || 'file', message }] } });
  }
  // Lỗi không lường trước: ghi log để sửa, trả câu chung cho người dùng
  console.error(err);
  res.status(500).json({ error: { code: 'INTERNAL_ERROR', message: ERRORS.INTERNAL_ERROR.message } });
});

module.exports = app;
