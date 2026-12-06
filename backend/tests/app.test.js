// Test khung: không cần MongoDB. Chạy: npm test
const app = require('../src/app');
const { AppError } = require('../src/utils/errors');

let server;
let baseUrl;

beforeAll(() => {
  server = app.listen(0); // cổng 0 = hệ điều hành tự chọn cổng trống
  baseUrl = 'http://localhost:' + server.address().port;
});

afterAll(() => server.close());

test('GET /health báo db down khi chưa kết nối MongoDB', async () => {
  const res = await fetch(baseUrl + '/health');
  expect(res.status).toBe(503);
  expect(await res.json()).toEqual({ data: { status: 'error', db: 'down' } });
});

test('đường dẫn không tồn tại trả NOT_FOUND đúng envelope', async () => {
  const res = await fetch(baseUrl + '/khong-co');
  expect(res.status).toBe(404);
  const body = await res.json();
  expect(body.error.code).toBe('NOT_FOUND');
  expect(body.error.message).toBe('Không tìm thấy dữ liệu');
});

test('AppError lấy HTTP status và message từ bảng mã lỗi', () => {
  const err = new AppError('CAMERA_LIMIT');
  expect(err.status).toBe(409);
  expect(err.message).toBe('Mỗi người cao tuổi tối đa 4 camera');
  expect(() => new AppError('MA_KHONG_CO')).toThrow();
});
