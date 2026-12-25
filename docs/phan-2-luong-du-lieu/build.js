// Ghép noi-dung.js + khung.html → index.html, tự dò số dòng code thật trong repo.
//   node docs/phan-2-luong-du-lieu/build.js          → ghi index.html
//   node docs/phan-2-luong-du-lieu/build.js --kiem   → chỉ kiểm, không ghi
// Mỗi bước có file + find. find phải có ở ĐÚNG 1 dòng của file; không có hoặc có nhiều dòng → báo lỗi, không ghi.
// Code thay đổi thì chạy lại script này để số dòng và đoạn code trên trang khớp code mới.
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');

const here = __dirname;
const root = path.join(here, '..', '..');
const AROUND = 3; // số dòng hiện thêm trên / dưới dòng chính

delete require.cache[require.resolve('./noi-dung.js')];
const { features, lookup, collections, faq } = require('./noi-dung.js');

const cache = {};
const linesOf = (file) => (cache[file] ??= fs.readFileSync(path.join(root, file), 'utf8').split(/\r?\n/));
const errors = [];
const code = {}; // "file:line" → { start, lines }

for (const f of features) {
  for (const flow of f.flows) {
    flow.steps.forEach((s, i) => {
      const where = `${f.id} · "${flow.name}" · bước ${i + 1}`;
      let lines;
      try {
        lines = linesOf(s.file);
      } catch {
        errors.push(`${where}: không mở được ${s.file}`);
        return;
      }
      const hits = [];
      lines.forEach((l, n) => l.includes(s.find) && hits.push(n));
      if (hits.length !== 1) {
        errors.push(`${where}: "${s.find}" có ở ${hits.length} dòng của ${s.file}${hits.length ? ' (' + hits.map((n) => n + 1).join(', ') + ')' : ''}`);
        return;
      }
      const n = hits[0];
      s.line = n + 1;
      const key = `${s.file}:${s.line}`;
      if (!code[key]) {
        const start = Math.max(0, n - AROUND);
        code[key] = { start: start + 1, lines: lines.slice(start, n + AROUND + 1) };
      }
      if (s.scr && !f.screens[s.scr]) errors.push(`${where}: màn "${s.scr}" chưa khai trong screens`);
    });
  }
}

if (errors.length) {
  console.error('Lỗi:\n- ' + errors.join('\n- '));
  process.exit(1);
}

let commit = '';
try {
  commit = execSync('git rev-parse --short HEAD', { cwd: root }).toString().trim();
} catch {}
const now = new Date();
const built = `${String(now.getDate()).padStart(2, '0')}/${String(now.getMonth() + 1).padStart(2, '0')}/${now.getFullYear()}`;

const steps = features.reduce((n, f) => n + f.flows.reduce((m, fl) => m + fl.steps.length, 0), 0);
console.log(`OK: ${features.length} chức năng, ${steps} bước, ${Object.keys(code).length} đoạn code.`);
if (process.argv.includes('--kiem')) process.exit(0);

const data = JSON.stringify({ features, lookup, collections, faq, code, commit, built, root: root.replace(/\\/g, '/') }).replace(/</g, '\\u003c');
const page = fs.readFileSync(path.join(here, 'khung.html'), 'utf8').replace('/*__DATA__*/', () => `const DATA = ${data};`);
fs.writeFileSync(path.join(here, 'index.html'), page);
console.log('Đã ghi docs/phan-2-luong-du-lieu/index.html');
