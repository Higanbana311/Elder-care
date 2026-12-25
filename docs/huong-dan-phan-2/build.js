// Ghép noi-dung.js + man-cu.js + khung.html → index.html, tự dò số dòng trong code thật.
//   node docs/huong-dan-phan-2/build.js          → ghi index.html
//   node docs/huong-dan-phan-2/build.js --kiem   → chỉ kiểm, không ghi
// Đoạn chữ cần tìm phải có ở ĐÚNG 1 dòng của file. Sai → báo lỗi, không ghi.
const fs = require('fs');
const path = require('path');
const { execSync } = require('child_process');
const { nen, thuoc, manCu, bang, tu, F } = require('./noi-dung.js');
const { TEN, ten } = require('./ten-man.js');
const ANH = require('./anh.js');
const sdb = require('./service-db.js');

const goc = path.join(__dirname, '..', '..');
const loi = [];
const nho = {};
const docFile = (file) => (nho[file] ??= fs.readFileSync(path.join(goc, file), 'utf8').split(/\r?\n/));
const thoat = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
const tenFile = (file) => file.split('/').pop();

// Số dòng (từ 1) của đoạn chữ. nhieu = true: cho phép có ở nhiều dòng, lấy dòng đầu.
function dong(file, find, noi) {
  let ds;
  try {
    ds = docFile(file).flatMap((l, i) => (l.includes(find) ? [i + 1] : []));
  } catch {
    loi.push(`${noi}: không mở được ${file}`);
    return 1;
  }
  if (ds.length !== 1) loi.push(`${noi}: "${find}" có ở ${ds.length} dòng [${ds}] trong ${file}`);
  return ds[0] || 1;
}
const link = (file, find, noi) => {
  const n = dong(file, find, noi);
  // <wbr>: chỗ được phép xuống dòng, để số dòng không bị cắt đôi
  return `<a class="vs" data-p="${file}:${n}">${tenFile(file).replace(/_/g, '_<wbr>').replace(/\.(service|routes|controller)/, '<wbr>.$1')}<span class="sd">:${n}</span></a>`;
};

// Đoạn code: dòng chính tô vàng, số dòng bấm được
function code(s, noi) {
  const n = dong(s.file, s.find, noi);
  const ds = docFile(s.file);
  const tuDong = Math.max(1, n - (s.truoc ?? 1));
  const den = Math.min(ds.length, n + (s.sau ?? 3));
  const lay = ds.slice(tuDong - 1, den);
  const lui = Math.min(...lay.filter((l) => l.trim()).map((l) => l.match(/^ */)[0].length));
  const html = lay.map((l, i) => {
    const so = tuDong + i;
    let chu = l.slice(lui);
    if (chu.length > 170) chu = chu.slice(0, 168) + ' …';
    // chú thích (sau // đứng đầu dòng hoặc sau dấu cách) tô màu khác
    const m = chu.match(/^(.*?)((?:^|\s)\/\/ .*|\{?\/\* .*)$/);
    const vien = m ? thoat(m[1]) + '<em>' + thoat(m[2]) + '</em>' : thoat(chu);
    return `<div${so === n ? ' class="hl"' : ''}><a data-p="${s.file}:${so}" title="Mở dòng ${so} trong VS Code">${so}</a>${vien || ' '}</div>`;
  });
  return `<figure><figcaption><a class="vs" data-p="${s.file}:${n}">${tenFile(s.file)}:${n}</a><button class="chep" type="button" data-c="${s.file}:${n}">Chép</button></figcaption><div class="cd" tabindex="0">${html.join('')}</div></figure>`;
}

// Dòng nhỏ trên tên bài: các màn của bài thuộc máy nào
// Từ "GET /elders/:id/medications" dò ra 3 trạm: dòng trong app.js → dòng trong file route → hàm trong controller
const linkDong = (file, n) => `<a class="vs" data-p="${file}:${n}">${tenFile(file).replace(/\.(routes|controller)/, '<wbr>.$1')}<span class="sd">:${n}</span></a>`;
function duongVao(api, noi) {
  const [, kieu, duong] = api.match(/^(GET|POST|PUT|DELETE) (\/[^\s?]*)/);
  const dau = '/' + duong.split('/')[1]; // "/elders"
  const sauDau = duong.slice(dau.length) || '/'; // "/:id/medications"
  const nApp = docFile(F.app).findIndex((l) => l.includes(`app.use('/api/v1${dau}', require(`)) + 1;
  const tenRoute = nApp && docFile(F.app)[nApp - 1].match(/routes\/([\w.]+)'/)[1];
  if (!tenRoute) return loi.push(`${noi}: app.js không có ${dau}`), '';
  const fRoute = `backend/src/routes/${tenRoute}.js`;
  const chu = docFile(fRoute);
  // Địa chỉ nằm cùng dòng với router.get( hoặc ở dòng ngay dưới; hàm là chữ "x.y" cuối cùng trước dấu ")"
  const i = chu.findIndex((l, k) => l.startsWith(`router.${kieu.toLowerCase()}(`) && (l.trim().endsWith('(') ? chu[k + 1] : l).includes(`'${sauDau}',`));
  if (i < 0) return loi.push(`${noi}: ${tenRoute} không có ${kieu} ${sauDau}`), '';
  let k = i;
  while (!/\);\s*$/.test(chu[k])) k++;
  const goi = chu.slice(i, k + 1).filter((l) => !/^\s*\/[/*]/.test(l)).join(' ').match(/(\w+)\.(\w+)\s*,?\s*\);\s*$/);
  const tenCtl = chu.join('\n').match(new RegExp(`const ${goi[1]} = require\\('\\.\\./controllers/([\\w.]+)'`))[1];
  const fCtl = `backend/src/controllers/${tenCtl}.js`;
  const nCtl = docFile(fCtl).findIndex((l) => l.startsWith(`async function ${goi[2]}(`)) + 1;
  if (!nCtl) loi.push(`${noi}: ${tenCtl} không có hàm ${goi[2]}`);
  return `<div class="vao">${linkDong(F.app, nApp)}<br>↓ ${linkDong(fRoute, i + 1)}<br>↓ ${linkDong(fCtl, nCtl)}</div>`;
}

const NHOM = { F: 'App người thân', E: 'Máy người già', C: 'Web CMS của nhân viên' };
const aiDung = (man) => [...new Set((man.match(/\b[EFC](?=\d\d)/g) || []).map((c) => NHOM[c]))].join(' · ') || 'Máy chủ, chạy ngầm';

const NOI = { app: 'Điện thoại', api: 'Cửa máy chủ', svc: 'Máy chủ xử lý', db: 'Database', band: 'Vòng tay' };
// Ảnh màn hình: bấm vào để phóng to. so = các nút được đánh số trên ảnh.
const daDung = new Set();
function anh(tenAnh, chu, so = [], lop = '') {
  if (!fs.existsSync(path.join(__dirname, 'anh', tenAnh + '.webp'))) loi.push(`thiếu ảnh ${tenAnh}`);
  const cms = tenAnh.startsWith('c');
  const cham = so.map(([n, x, y]) => `<i class="cham" style="left:${x}%;top:${y}%">${n}</i>`).join('');
  return `<figure class="anh ${cms ? 'cms' : 'may'} ${lop}"><button type="button" class="phong" aria-label="Phóng to: ${thoat(chu)}"><img src="anh/${tenAnh}.webp" alt="${thoat(chu)}" loading="lazy">${cham}</button>${lop ? '' : `<figcaption>${chu}</figcaption>`}</figure>`;
}

const buoc = (ds, noi, anhBuoc = []) =>
  ds.map((s, i) => {
    const a = anhBuoc.find(([dau]) => s.title.startsWith(dau));
    if (a) daDung.add(a);
    const web = s.st === 'app' && s.file.startsWith('cms/');
    return `<li${s.loi ? ' class="loi"' : ''}><div><div class="so"><i>${i + 1}</i><span class="noi ${s.st}">${web ? 'Web CMS' : NOI[s.st]}</span></div><h3>${ten(s.title)}</h3><p>${ten(s.say)}</p>${s.db ? `<div class="ghi">${thoat(ten(s.db))}</div>` : ''}${a ? anh(a[1], ten(s.title), [], 'nho') : ''}</div>${code(s, `${noi} bước ${i + 1}`)}</li>`;
  }).join('\n');

const bai = (x) => `<section id="${x.id}">
<p class="man-nao">${aiDung(x.man)}</p><h2>${x.name}</h2><p class="tom">${ten(x.tom)}</p>
<div class="anhs">${ANH[x.id].map((a) => anh(a.anh, a.chu, a.so)).join('')}</div>
<p class="man-nao">Số tròn trên ảnh là số thứ tự của nút trong bảng dưới. Bấm vào ảnh để phóng to.</p>
<div class="tab"><table class="nutb"><thead><tr><th>#</th><th>Nút</th><th>Code của nút</th><th>API và đường vào máy chủ</th><th>Service làm việc</th><th>Database</th></tr></thead><tbody>${x.nut.map(([nut, f1, t1, api, f2, t2, db], i) => `<tr><td class="stt"><i class="cham">${i + 1}</i></td><td>${ten(nut)}</td><td data-l="Code">${link(f1, t1, x.id + ' nút ' + nut)}</td><td data-l="API">${/^(GET|POST|PUT|DELETE)/.test(api) ? `<code>${api}</code>${duongVao(api, x.id + ' nút ' + nut)}` : ten(api)}</td><td data-l="Service">${f2 ? link(f2, t2, x.id + ' nút ' + nut) : '—'}</td><td data-l="Database">${db}</td></tr>`).join('')}</tbody></table></div>
${x.flows.map((w, i) => `<details class="duong"${i === 0 ? ' open' : ''}><summary>${ten(w.name)} <small>· ${w.steps.length} bước</small></summary><ol class="buoc">${buoc(w.steps, x.id + ' · ' + w.name, ANH.buoc[x.id])}</ol></details>`).join('\n')}
<div class="hoi"><h3 style="margin-top:20px">Thầy có thể hỏi</h3>${x.hoi.map(([h, d]) => `<details><summary>${ten(h)}</summary><p>${ten(d)}</p></details>`).join('')}</div>
<label class="hieu"><input type="checkbox" id="hieu-${x.id}" data-b="${x.id}"> Tôi kể lại được bài này</label>
</section>`;

const nav = [
  ['Mở đầu', [['bat-dau', 'Bắt đầu từ đây', ''], ['duong-chung', 'Đường đi chung', ''], ['service-database', 'Từ service đến database', '']]],
  ['Nhắc uống thuốc (màn mới)', thuoc.map((x) => [x.id, x.name, x.man])],
  ['Hồ sơ và thiết bị (màn cũ)', manCu.map((x) => [x.id, x.name, x.man])],
  ['Tra cứu', [['database', 'Database', ''], ['tu-dien', 'Từ điển', '']]],
].map(([t, ds]) => `<b>${t}</b>` + ds.map(([id, n]) => `<a href="#${id}"><span>${n}</span></a>`).join('')).join('');

const sim = Object.fromEntries(Object.entries({
  due: [F.sMed, 'function isDue(medication, scheduledAt, now) {', 'isDue()'],
  tao: [F.job, 'async function createDueDoses(now) {', 'createDueDoses()'],
  mo: [F.e03, 'Future<void> checkMedications() async {', 'checkMedications()'],
  uong: [F.e05, 'Future<void> markTaken(String logId) async {', 'markTaken() trên điện thoại'],
  doi: [F.sMed, 'async function markTaken(elder, logId) {', 'markTaken() ở máy chủ'],
  bo: [F.job, 'async function markMissedDoses(now) {', 'markMissedDoses()'],
}).map(([k, [f, t, ten]]) => [k, { p: `${f}:${dong(f, t, 'mô phỏng')}`, t: ten }]));

// Bài "Từ service đến database": lấy nguyên hàm thật, tìm dòng của từng bước bên trong hàm đó
const chay = sdb.chay.map((h) => {
  const dau = dong(F.sMed, h.ham, 'chạy thử ' + h.id);
  const chu = docFile(F.sMed);
  let cuoi = dau;
  while (chu[cuoi - 1] !== '}') cuoi++;
  const ham = chu.slice(dau - 1, cuoi);
  const buocHam = h.buoc.map((x) => {
    const ds = ham.flatMap((l, i) => (l.includes(x.d) ? [i] : []));
    if (ds.length !== 1) loi.push(`chạy thử ${h.id}: "${x.d}" có ở ${ds.length} dòng của hàm`);
    return { ...x, d: ds[0] };
  });
  const html = ham.map((l, i) => {
    const m = l.match(/^(.*?)((?:^|\s)\/\/ .*)$/);
    return `<div data-i="${i}"><a data-p="${F.sMed}:${dau + i}" title="Mở dòng ${dau + i} trong VS Code">${dau + i}</a>${m ? thoat(m[1]) + '<em>' + thoat(m[2]) + '</em>' : thoat(l)}</div>`;
  }).join('');
  return { id: h.id, ten: h.ten, html, thuoc: h.thuoc, lieu: h.lieu, buoc: buocHam };
});

// Bảng tên màn ↔ file code
const manCuaBan = [
  ['F04', F.f04], ['F05', F.f05], ['F06', F.f06], ['F07', F.f07], ['F08', F.f08], ['F09', F.f09], ['F13', F.f13], ['F14', F.f14],
  ['F24', F.f24], ['F25', F.f25], ['F26', F.f26], ['E01', F.e01], ['E02', F.e02], ['E05', F.e05], ['C21', F.c21],
];

const thay = {
  MAN: manCuaBan.map(([ma, file]) => `<tr><td>${TEN[ma].replace(/^(màn|trang) /, '')}</td><td data-l="Ai dùng">${NHOM[ma[0]]}</td><td data-l="File code"><a class="vs" data-p="${file}:1">${tenFile(file)}</a></td></tr>`).join(''),
  NAV: nav,
  VIDU: link(F.f25, 'Future<void> save() async {', 'ví dụ'),
  NEN: buoc(nen, 'nền tảng'),
  BANGNAO: bang.map(([tenBang, file, la]) => { const m = docFile(file).join('\n').match(/mongoose\.model\('(\w+)'/); if (!m) loi.push('không thấy tên model trong ' + file); return `<tr><td><code>${m && m[1]}</code></td><td data-l="Bảng"><code>${tenBang}</code></td><td data-l="Chứa gì">${la}</td><td data-l="File khai cột"><a class="vs" data-p="${file}:1">${tenFile(file)}</a></td></tr>`; }).join(''),
  LENH: sdb.lenh.map(([viec, l, excel, f, t]) => `<tr><td>${viec}</td><td data-l="Lệnh"><code>${thoat(l)}</code></td><td data-l="Giống Excel">${excel}</td><td data-l="Ví dụ">${link(f, t, 'lệnh ' + viec)}</td></tr>`).join(''),
  KYHIEU: sdb.kyHieu.map(([a, c, f, t]) => `<tr><td><code>${thoat(a)}</code></td><td data-l="Nghĩa">${c}</td><td data-l="Ví dụ">${link(f, t, 'ký hiệu ' + a)}</td></tr>`).join(''),
  LUYEN: sdb.luyen.map(([f, t, d], i) => `<li>${code({ file: f, find: t, truoc: 0, sau: 0 }, 'luyện ' + (i + 1))}<div class="hoi"><details><summary>Xem đáp án</summary><p>${d}</p></details></div></li>`).join(''),
  CHAY: JSON.stringify(chay).replace(/<\//g, '<\\/'),
  BAI: [...thuoc, ...manCu].map(bai).join('\n'),
  BANG: bang.map(([tenBang, file, la, o, ai]) => `<h3 style="margin-top:22px"><code>${tenBang}</code> · ${la} · <a class="vs" data-p="${file}:1">${tenFile(file)}</a></h3><p class="man-nao">${ten(ai)}</p><div class="tab"><table><tbody>${o.map(([a, c]) => `<tr><td style="width:42%"><code>${a}</code></td><td>${c}</td></tr>`).join('')}</tbody></table></div>`).join(''),
  TU: tu.map(([a, c, f, t]) => `<tr><td><code>${a}</code></td><td data-l="Nghĩa">${c}</td><td data-l="Ví dụ">${link(f, t, 'từ điển ' + a)}</td></tr>`).join(''),
  GOC: path.resolve(goc).replace(/\\/g, '/'),
  SIMLINK: JSON.stringify(sim),
  COMMIT: execSync('git rev-parse --short HEAD', { cwd: goc }).toString().trim(),
};
let html = fs.readFileSync(path.join(__dirname, 'khung.html'), 'utf8');
for (const [k, v] of Object.entries(thay)) html = html.split(`%%${k}%%`).join(v);

for (const [id, ds] of Object.entries(ANH.buoc)) for (const a of ds) if (!daDung.has(a)) loi.push(`anh.js: bài ${id} không có bước bắt đầu bằng "${a[0]}"`);

if (loi.length) {
  console.error(`CÓ ${loi.length} LỖI:\n` + loi.join('\n'));
  process.exit(1);
}
const soBuoc = (html.match(/<figure>/g) || []).length;
const soAnh = (html.match(/<img /g) || []).length;
if (!process.argv.includes('--kiem')) fs.writeFileSync(path.join(__dirname, 'index.html'), html);
console.log(`OK: ${thuoc.length + manCu.length} bài, ${soBuoc} đoạn code, ${soAnh} ảnh, ${(html.match(/data-p=/g) || []).length} chỗ bấm mở VS Code, ${(html.length / 1024).toFixed(0)} KB`);
