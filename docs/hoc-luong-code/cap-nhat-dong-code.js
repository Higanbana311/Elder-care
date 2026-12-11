// Ghép nội dung bài học (noi-dung/*.json) vào index.html và dò số dòng code thật.
//   node docs/hoc-luong-code/cap-nhat-dong-code.js                      → ghép tất cả, ghi vào index.html
//   node docs/hoc-luong-code/cap-nhat-dong-code.js --kiem noi-dung/F06.json → chỉ kiểm 1 file, in dòng code tìm được, không ghi gì
// Mỗi bước có file + tim (đoạn chữ). Script tìm dòng chứa đoạn chữ đó. Không có hoặc có ở nhiều dòng → báo lỗi, không ghi.
const fs = require('fs');
const path = require('path');

const here = __dirname;
const root = path.join(here, '..', '..');
const page = path.join(here, 'index.html');
const AROUND = 4; // số dòng hiện thêm phía trên và phía dưới khi bấm "Xem code xung quanh"

const args = process.argv.slice(2);
const checkOnly = args[0] === '--kiem';
const jsonFiles = checkOnly
  ? args.slice(1).map((f) => path.resolve(f))
  : fs.readdirSync(path.join(here, 'noi-dung')).filter((f) => f.endsWith('.json')).map((f) => path.join(here, 'noi-dung', f));

const errors = [];
const code = {};
const screens = [];
const fileCache = {};
const readLines = (file) => (fileCache[file] ??= fs.readFileSync(path.join(root, file), 'utf8').split(/\r?\n/));

for (const jsonFile of jsonFiles) {
  let screen;
  try {
    screen = JSON.parse(fs.readFileSync(jsonFile, 'utf8'));
  } catch (e) {
    errors.push(`${path.basename(jsonFile)}: JSON sai cú pháp — ${e.message}`);
    continue;
  }
  screens.push(screen);
  for (const key of ['id', 'name', 'thuTu', 'nhom', 'gioiThieu', 'actions']) {
    if (screen[key] === undefined) errors.push(`${path.basename(jsonFile)}: thiếu "${key}"`);
  }
  for (const action of screen.actions || []) {
    for (const [k, step] of (action.steps || []).entries()) {
      const where = `${screen.id} · "${action.label}" · bước ${k + 1}`;
      for (const key of ['tr', 'huong', 'file', 'tim', 'title', 'say', 'vi']) {
        if (step[key] === undefined) errors.push(`${where}: thiếu "${key}"`);
      }
      if (!(step.tr >= 0 && step.tr <= 4)) errors.push(`${where}: "tr" phải từ 0 đến 4`);
      if (!['di', 've', 'loi'].includes(step.huong)) errors.push(`${where}: "huong" phải là di | ve | loi`);
      if (!step.file || !step.tim) continue;
      let lines;
      try {
        lines = readLines(step.file);
      } catch {
        errors.push(`${where}: không mở được file ${step.file}`);
        continue;
      }
      const hits = lines.flatMap((l, n) => (l.includes(step.tim) ? [n + 1] : []));
      if (hits.length !== 1) {
        errors.push(`${where}: "${step.tim}" có ở ${hits.length} dòng trong ${step.file}${hits.length ? ' (' + hits.join(', ') + ')' : ''}`);
        continue;
      }
      const line = hits[0];
      const from = Math.max(1, line - AROUND);
      code[step.file + '|' + step.tim] = { line, from, lines: lines.slice(from - 1, line + AROUND) };
      if (checkOnly) {
        console.log(`\n### ${where} — ${step.title}  (${step.file}:${line})`);
        for (let n = from; n <= Math.min(lines.length, line + 2); n++) console.log((n === line ? '>>' : '  ') + String(n).padStart(4) + ' ' + lines[n - 1]);
      }
    }
  }
}

if (errors.length) {
  console.error('\nCó lỗi, chưa ghi gì. Sửa rồi chạy lại:\n- ' + errors.join('\n- '));
  process.exit(1);
}
if (checkOnly) {
  console.log(`\nOK: ${Object.keys(code).length} dòng code tìm được, không lỗi.`);
  process.exit(0);
}

// "<" → \u003c để chữ như "</script>" trong code không làm vỡ trang
const embed = (obj) => JSON.stringify(obj).replace(/</g, '\\u003c');
screens.sort((a, b) => a.thuTu - b.thuTu);
let html = fs.readFileSync(page, 'utf8');
html = html.replace(/(<script type="application\/json" id="luong">)[\s\S]*?(<\/script>)/, (_, a, b) => a + embed({ screens }) + b);
html = html.replace(/(<script type="application\/json" id="code">)[\s\S]*?(<\/script>)/, (_, a, b) => a + embed(code) + b);
fs.writeFileSync(page, html);
console.log(`Đã ghép ${screens.length} màn, ${Object.keys(code).length} dòng code vào index.html.`);
