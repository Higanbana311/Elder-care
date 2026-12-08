// Controller cho /device (máy NCT): kiểm khóa thiết bị (trừ pair) → gọi service → trả { data }.
const deviceService = require('../services/device.service');

async function pair(req, res) {
  res.status(201).json({ data: await deviceService.pair(req.body) });
}

async function me(req, res) {
  const elder = await deviceService.checkDevice(req);
  res.json({ data: await deviceService.me(elder) });
}

async function setPushToken(req, res) {
  const elder = await deviceService.checkDevice(req);
  await deviceService.setPushToken(elder, req.body);
  res.status(204).end();
}

async function sos(req, res) {
  const elder = await deviceService.checkDevice(req);
  res.status(201).json({ data: await deviceService.sos(elder, req.body) });
}

module.exports = { pair, me, setPushToken, sos };
