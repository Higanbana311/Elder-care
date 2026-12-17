// Controller cho /device (máy NCT): kiểm khóa thiết bị (trừ pair) → gọi service → trả { data }.
const deviceService = require('../services/device.service');
const heartRateService = require('../services/heartRate.service');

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

async function heartRate(req, res) {
  const elder = await deviceService.checkDevice(req);
  res.json({ data: await heartRateService.ingest(elder, req.body) });
}

async function ok(req, res) {
  const elder = await deviceService.checkDevice(req);
  await deviceService.ok(elder);
  res.status(204).end();
}

module.exports = { pair, me, setPushToken, sos, heartRate, ok };
