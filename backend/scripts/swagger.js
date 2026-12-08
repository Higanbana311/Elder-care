// Sinh tài liệu Swagger từ routes: npm run swagger → src/config/swagger.json
// Xem tại http://localhost:3000/api/docs. Thêm / sửa route xong thì chạy lại lệnh này.
// Ô nhập (body) của từng API khai báo bằng chú thích "#swagger.requestBody" ngay trong file routes.
const swaggerAutogen = require('swagger-autogen')({ openapi: '3.0.0' });

const doc = {
  info: {
    title: 'ElderCare API',
    description:
      'Bấm "Authorize", dán token (lấy ở data.token của POST /auth/login) để gọi các API cần đăng nhập. ' +
      'Tài khoản mẫu (npm run seed), mật khẩu Demo12345: 0900000002 NV theo dõi (CMS), 0900000003 NV hiện trường (APP).',
  },
  servers: [{ url: 'http://localhost:3000' }],
  components: {
    securitySchemes: {
      bearerAuth: { type: 'http', scheme: 'bearer' },
      // Máy NCT: dán deviceKey lấy ở data.deviceKey của POST /device/pair
      deviceKey: { type: 'apiKey', in: 'header', name: 'X-Device-Key' },
      // Dịch vụ AI: giá trị AI_SERVICE_TOKEN trong .env
      serviceToken: { type: 'apiKey', in: 'header', name: 'X-Service-Token' },
    },
  },
  security: [{ bearerAuth: [] }],
};

swaggerAutogen('../src/config/swagger.json', ['../src/app.js'], doc);
