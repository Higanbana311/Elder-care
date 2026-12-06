// Giá trị enum dùng chung (LLD §0). Model và service lấy từ đây, không gõ chuỗi tay ở nơi khác.

const ROLES = ['FAMILY', 'MONITOR', 'RESPONDER', 'ADMIN'];
const USER_STATUS = ['ACTIVE', 'LOCKED'];
const AVAILABILITY = ['AVAILABLE', 'BUSY']; // chỉ nhân viên hiện trường

// Vai trò được đăng nhập ở mỗi kênh (FR-02)
const CHANNEL_ROLES = {
  APP: ['FAMILY', 'RESPONDER'],
  CMS: ['MONITOR', 'ADMIN'],
};

module.exports = { ROLES, USER_STATUS, AVAILABILITY, CHANNEL_ROLES };
