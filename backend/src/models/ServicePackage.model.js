// Collection service_packages — gói dịch vụ Admin định nghĩa (LLD §1.9)
const mongoose = require('mongoose');
const { TIERS } = require('../utils/enums');

const servicePackageSchema = new mongoose.Schema(
  {
    name: { type: String, required: true },
    tier: { type: String, enum: TIERS, required: true },
    durationDays: { type: Number, required: true }, // 1–365
    price: { type: Number, required: true }, // VND
    description: { type: String },
    active: { type: Boolean, default: true }, // đang bán
  },
  { timestamps: true, collection: 'service_packages' },
);

module.exports = mongoose.model('ServicePackage', servicePackageSchema);
