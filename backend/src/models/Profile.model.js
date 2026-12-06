// Collection profiles — hồ sơ cá nhân, mỗi user đúng 1 bản (LLD §1.3)
const mongoose = require('mongoose');

const profileSchema = new mongoose.Schema(
  {
    userId: { type: mongoose.Schema.Types.ObjectId, ref: 'User', required: true, unique: true },
    fullName: { type: String, required: true },
    dob: { type: Date },
  },
  { timestamps: true },
);

module.exports = mongoose.model('Profile', profileSchema);
