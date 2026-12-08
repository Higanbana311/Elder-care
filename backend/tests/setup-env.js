// Biến môi trường cho test (Jest chạy file này trước mỗi file test). Không dùng .env thật.
process.env.JWT_SECRET = 'test-secret';
process.env.FIELD_ENC_KEY = '11'.repeat(32);
process.env.MONGO_URI = process.env.MONGO_URI_TEST; // do tests/global-setup.js đặt
process.env.AI_SERVICE_TOKEN = 'test-ai-token';
process.env.MEDIAMTX_HLS = 'http://mediamtx.test:8888'; // FR-41: có máy chủ HLS (MEDIAMTX_API để trống → không gọi API điều khiển)
