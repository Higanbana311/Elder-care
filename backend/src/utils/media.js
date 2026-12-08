// Lưu tệp trên Cloudinary chế độ authenticated (QT-16, LLD §2.2): chỉ tải được qua URL có chữ ký, hạn CFG-15.
// SDK tự đọc biến môi trường CLOUDINARY_URL (dạng cloudinary://<key>:<secret>@<cloud>).
const cloudinary = require('cloudinary').v2;
const multer = require('multer');
const C = require('../config/constants');
const env = require('../config/env');

function requireConfig() {
  if (!env.CLOUDINARY_URL) throw new Error('Thiếu biến môi trường CLOUDINARY_URL (xem .env.example)');
}

// Tải buffer lên → { publicId, resourceType, format, bytes }. resource_type 'auto': Cloudinary tự nhận ảnh / PDF.
function upload(buffer, { folder }) {
  requireConfig();
  return new Promise((resolve, reject) => {
    const stream = cloudinary.uploader.upload_stream({ folder, type: 'authenticated', resource_type: 'auto' }, (err, r) => {
      if (err) return reject(err);
      resolve({ publicId: r.public_id, resourceType: r.resource_type, format: r.format, bytes: r.bytes });
    });
    stream.end(buffer);
  });
}

// URL tải có chữ ký, hết hạn sau CFG-15
function signedUrl({ publicId, resourceType, format }) {
  requireConfig();
  const expiresAt = Math.floor(Date.now() / 1000) + C.MEDIA_URL_MINUTES * 60;
  return cloudinary.utils.private_download_url(publicId, format, { resource_type: resourceType, type: 'authenticated', expires_at: expiresAt });
}

// Xóa tệp. Lỗi chỉ ghi log: bản ghi DB đã xóa rồi, tệp mồ côi không ai tải được (URL cần chữ ký).
async function destroy({ publicId, resourceType }) {
  try {
    requireConfig();
    await cloudinary.uploader.destroy(publicId, { resource_type: resourceType, type: 'authenticated', invalidate: true });
  } catch (err) {
    console.error('Không xóa được tệp Cloudinary', publicId, err.message);
  }
}

// Nhận 1 tệp multipart vào RAM (không ghi đĩa). Giới hạn cứng 5 MB; service kiểm lại loại tệp (V-FILE).
const uploadOne = (field) => multer({ storage: multer.memoryStorage(), limits: { fileSize: C.MEDICAL_FILE_MAX_BYTES } }).single(field);

// Phát hiện ngã từ AI (#78): ô image (JPG) + clip (MP4). Giới hạn cứng theo clip 20 MB; service kiểm từng tệp.
const uploadDetection = multer({ storage: multer.memoryStorage(), limits: { fileSize: C.DETECTION_CLIP_MAX_BYTES } }).fields([
  { name: 'image', maxCount: 1 },
  { name: 'clip', maxCount: 1 },
]);

module.exports = { upload, signedUrl, destroy, uploadOne, uploadDetection };
