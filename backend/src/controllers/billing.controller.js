// Controller gói & thanh toán. IPN và trang trả về không cần đăng nhập và không dùng envelope { data } (api-spec §1.3).
const authService = require('../services/auth.service');
const billingService = require('../services/billing.service');

async function listPackages(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await billingService.listPackages(user) });
}

async function listSubscriptions(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await billingService.listSubscriptions(user, req.params.id) });
}

async function subscribe(req, res) {
  const { user } = await authService.checkLogin(req);
  res.status(201).json({ data: await billingService.subscribe(user, req.params.id, req.body, req.ip) });
}

async function listPayments(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await billingService.listPayments(user, req.query) });
}

async function getPayment(req, res) {
  const { user } = await authService.checkLogin(req);
  res.json({ data: await billingService.getPayment(user, req.params.id) });
}

async function vnpayIpn(req, res) {
  res.json(await billingService.handleVnpayIpn(req.query));
}

async function momoIpn(req, res) {
  res.status(await billingService.handleMomoIpn(req.body)).end();
}

// Trang người dùng thấy sau khi trả tiền trên trình duyệt: chỉ có nút mở lại app
async function returnPage(req, res) {
  const paymentId = await billingService.paymentIdForReturn(req.query);
  const link = 'eldercare://payment-result' + (paymentId ? '?paymentId=' + paymentId : '');
  res.type('html').send(`<!DOCTYPE html>
<html lang="vi"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>ElderCare</title></head>
<body style="font-family:sans-serif;text-align:center;padding:48px 16px">
<p style="font-size:18px">Đã ghi nhận. Kết quả thanh toán hiện trong ứng dụng ElderCare.</p>
<p><a href="${link}" style="display:inline-block;padding:14px 28px;background:#0B6E79;color:#fff;border-radius:8px;text-decoration:none;font-size:18px">Quay lại ứng dụng</a></p>
</body></html>`);
}

module.exports = { listPackages, listSubscriptions, subscribe, listPayments, getPayment, vnpayIpn, momoIpn, returnPage };
