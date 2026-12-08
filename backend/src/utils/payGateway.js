// Gọi cổng thanh toán VNPay (API 2.1.0) và MoMo (v2 captureWallet) trực tiếp, không SDK (techstack T-11).
// Mỗi cổng 2 việc: tạo link thanh toán, kiểm IPN (chữ ký đúng không, đơn nào, bao nhiêu tiền, thành công không).
const crypto = require('node:crypto');
const env = require('../config/env');
const C = require('../config/constants');

function hmac(algo, secret, data) {
  return crypto.createHmac(algo, secret).update(Buffer.from(data, 'utf8')).digest('hex');
}

// So 2 chữ ký hex, không lộ thời gian so sánh
function sameHex(a, b) {
  return typeof a === 'string' && typeof b === 'string' && a.length === b.length &&
    crypto.timingSafeEqual(Buffer.from(a.toLowerCase()), Buffer.from(b.toLowerCase()));
}

const RETURN_URL = () => env.PUBLIC_URL + '/api/v1/payments/return';

// ---------- VNPay ----------

// Chuỗi ký theo mẫu Node của VNPay: khóa xếp a→z, giá trị encodeURIComponent với khoảng trắng thành "+"
function vnpQuery(params) {
  return Object.keys(params)
    .sort()
    .map((k) => k + '=' + encodeURIComponent(params[k]).replace(/%20/g, '+'))
    .join('&');
}

// Query string đã ký (thêm vnp_SecureHash) — dùng cho link thanh toán và script giả IPN
function vnpaySigned(params) {
  const query = vnpQuery(params);
  return query + '&vnp_SecureHash=' + hmac('sha512', env.VNP_HASH_SECRET, query);
}

// yyyyMMddHHmmss giờ Việt Nam
function vnpTime(date) {
  return new Date(date.getTime() + 7 * 3600 * 1000).toISOString().replace(/\D/g, '').slice(0, 14);
}

// Link thanh toán VNPay. Chỉ ký tại chỗ, không gọi mạng.
function vnpayPayUrl({ orderId, amount, createdAt }, ip) {
  if (!env.VNP_TMN_CODE || !env.VNP_HASH_SECRET) throw new Error('Thiếu VNP_TMN_CODE / VNP_HASH_SECRET');
  const params = {
    vnp_Version: '2.1.0',
    vnp_Command: 'pay',
    vnp_TmnCode: env.VNP_TMN_CODE,
    vnp_Amount: amount * 100, // VNPay tính theo đơn vị 1/100 đồng
    vnp_CurrCode: 'VND',
    vnp_TxnRef: orderId,
    vnp_OrderInfo: 'Thanh toan goi ElderCare ' + orderId,
    vnp_OrderType: 'other',
    vnp_Locale: 'vn',
    vnp_ReturnUrl: RETURN_URL(),
    vnp_IpAddr: (ip || '127.0.0.1').replace(/^::ffff:/, ''),
    vnp_CreateDate: vnpTime(createdAt),
    vnp_ExpireDate: vnpTime(new Date(createdAt.getTime() + C.PAYMENT_PENDING_MINUTES * 60000)),
  };
  return env.VNP_URL + '?' + vnpaySigned(params);
}

// IPN VNPay (query string) → { ok, orderId, amount, success, txnId }
function vnpayVerify(query) {
  const { vnp_SecureHash, vnp_SecureHashType, ...params } = query;
  const signed = Object.fromEntries(Object.entries(params).filter(([k]) => k.startsWith('vnp_')));
  const ok = !!env.VNP_HASH_SECRET && sameHex(hmac('sha512', env.VNP_HASH_SECRET, vnpQuery(signed)), vnp_SecureHash);
  return {
    ok,
    orderId: query.vnp_TxnRef,
    amount: Number(query.vnp_Amount) / 100,
    success: query.vnp_ResponseCode === '00' && query.vnp_TransactionStatus === '00',
    txnId: query.vnp_TransactionNo,
  };
}

// ---------- MoMo ----------

// Tạo giao dịch MoMo → payUrl. Có gọi mạng tới MoMo.
async function momoPayUrl({ orderId, amount }) {
  if (!env.MOMO_PARTNER_CODE || !env.MOMO_ACCESS_KEY || !env.MOMO_SECRET_KEY) throw new Error('Thiếu khóa MoMo');
  const body = {
    partnerCode: env.MOMO_PARTNER_CODE,
    requestId: orderId,
    amount,
    orderId,
    orderInfo: 'Thanh toan goi ElderCare ' + orderId,
    redirectUrl: RETURN_URL(),
    ipnUrl: env.PUBLIC_URL + '/api/v1/payments/momo/ipn',
    requestType: 'captureWallet',
    extraData: '',
    lang: 'vi',
  };
  const raw =
    `accessKey=${env.MOMO_ACCESS_KEY}&amount=${amount}&extraData=&ipnUrl=${body.ipnUrl}&orderId=${orderId}` +
    `&orderInfo=${body.orderInfo}&partnerCode=${body.partnerCode}&redirectUrl=${body.redirectUrl}` +
    `&requestId=${orderId}&requestType=captureWallet`;
  body.signature = hmac('sha256', env.MOMO_SECRET_KEY, raw);
  const res = await fetch(env.MOMO_URL, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(body),
    signal: AbortSignal.timeout(15000),
  });
  const data = await res.json();
  if (data.resultCode !== 0 || !data.payUrl) throw new Error('MoMo từ chối: ' + data.resultCode + ' ' + data.message);
  return data.payUrl;
}

// IPN MoMo (JSON body) → { ok, orderId, amount, success, txnId }
function momoVerify(b = {}) {
  const raw =
    `accessKey=${env.MOMO_ACCESS_KEY}&amount=${b.amount}&extraData=${b.extraData}&message=${b.message}` +
    `&orderId=${b.orderId}&orderInfo=${b.orderInfo}&orderType=${b.orderType}&partnerCode=${b.partnerCode}` +
    `&payType=${b.payType}&requestId=${b.requestId}&responseTime=${b.responseTime}&resultCode=${b.resultCode}&transId=${b.transId}`;
  const ok = !!env.MOMO_SECRET_KEY && sameHex(hmac('sha256', env.MOMO_SECRET_KEY, raw), b.signature);
  return { ok, orderId: b.orderId, amount: Number(b.amount), success: Number(b.resultCode) === 0, txnId: b.transId && String(b.transId) };
}

module.exports = { vnpayPayUrl, vnpayVerify, vnpaySigned, momoPayUrl, momoVerify, hmac };
