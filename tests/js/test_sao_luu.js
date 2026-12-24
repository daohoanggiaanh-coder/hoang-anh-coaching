// Chạy Code.gs thật với Google giả: chọn bản dọn, sao lưu, lỗi, không đụng file lạ
const fs = require('fs'), vm = require('vm'), assert = require('assert');
function moi(opt = {}) {
  const props = { TOKEN: 't' }, mail = [], files = {}; let n = 0, trig = [];
  const F = (id, ten, luc) => ({ id, ten, luc, mo: '', rac: false, getId() { return id; }, getName() { return this.ten; }, getDescription() { return this.mo; },
    setDescription(x) { this.mo = x; }, getDateCreated() { return { getTime: () => this.luc }; }, setTrashed(b) { this.rac = b; },
    makeCopy(t) { if (opt.hong) throw new Error('Drive đầy'); const f = files['c' + (++n)] = F('c' + n, t, 9e15 + n); return f; } });
  files.goc = F('goc', 'goc', 0);
  const folder = { getId: () => 'fd', isTrashed: () => false, getUrl: () => 'url', getFiles() { const a = Object.values(files).filter(f => f.id !== 'goc' && !f.rac); let i = 0; return { hasNext: () => i < a.length, next: () => a[i++] }; } };
  const ss = lech => ({ getId: () => 'goc', getSheetByName: k => ({ getLastRow: () => 11 - (lech && k === 'NhatKy' ? 1 : 0) }) });
  const c = { console, JSON, Object, String, Math, Date, RegExp, Error,
    PropertiesService: { getScriptProperties: () => ({ getProperty: k => props[k] ?? null, setProperty: (k, v) => { props[k] = v; }, deleteProperty: k => { delete props[k]; } }) },
    ContentService: { MimeType: {}, createTextOutput: t => ({ setMimeType: () => t }) }, Logger: { log() {} },
    Utilities: { formatDate: () => opt.luc || '2026-12-24 02:10' }, Session: { getEffectiveUser: () => ({ getEmail: () => 'toi' }) },
    MailApp: { sendEmail: (...a) => mail.push(a) }, LockService: { getScriptLock: () => ({ waitLock() {}, releaseLock() { c.nha = true; } }) },
    DriveApp: { createFolder: () => folder, getFolderById: () => folder, getFileById: id => files[id] },
    SpreadsheetApp: { getActive: () => ss(false), flush() {}, openById: () => ss(opt.lech) },
    ScriptApp: { getProjectTriggers: () => trig, deleteTrigger: t => { trig = trig.filter(x => x !== t); },
      newTrigger: h => { const o = { timeBased: () => o, everyDays: () => o, atHour: () => o, inTimezone: () => o, create: () => trig.push({ getHandlerFunction: () => h }) }; return o; } } };
  vm.createContext(c); vm.runInContext(fs.readFileSync(__dirname + '/../../apps_script/Code.gs', 'utf8'), c);
  return { c, props, mail, files, F, trig: () => trig };
}
const goi = (m, b) => JSON.parse(m.c.doPost({ postData: { contents: JSON.stringify(b) } }));
// 1. quy tắc giữ: 200 ngày liên tiếp, thêm 2 bản tay hôm nay
let m = moi(), ds = [];
for (let i = 0; i < 200; i++) { const d = new Date(Date.UTC(2026, 11, 24 - i)).toISOString().slice(0, 10); ds.push({ id: d, ngay: d, luc: 2e6 - i }); }
ds.push({ id: 'tay1', ngay: '2026-12-24', luc: 3e6 }, { id: 'tay2', ngay: '2026-12-24', luc: 3e6 + 1 });
const xoa = new Set(m.c.chonXoa_(ds)), giu = ds.filter(x => !xoa.has(x.id)).map(x => x.id);
for (let i = 0; i < 14; i++) assert(giu.includes(ds[i].id));
assert(giu.includes('tay1') && giu.includes('tay2'));
['2026-12-01', '2026-11-01', '2026-10-01', '2026-09-01', '2026-08-01', '2026-07-01'].forEach(d => assert(giu.includes(d), d));
assert.strictEqual(giu.length, 14 + 2 + 6); assert.strictEqual(m.c.chonXoa_([]).length, 0);
// 2. sao lưu tốt + sai token bị chặn + không dọn file lạ
m = moi();
m.files.la = m.F('la', 'v1_2020-01-01_HAC_Du_lieu', 1);          // tên giống nhưng không có nhãn
assert.strictEqual(goi(m, { token: 'sai', action: 'sao_luu' }).ok, false); assert.strictEqual(Object.keys(m.files).length, 2);
for (let i = 1; i <= 20; i++) { const d = '2026-0' + (i % 6 + 1) + '-' + String(i + 5).padStart(2, '0'); const f = m.files['o' + i] = m.F('o' + i, 'v5.12_' + d + '_HAC_Du_lieu', i); f.mo = 'HAC_SAO_LUU'; }
const r = goi(m, { token: 't', action: 'sao_luu' });
assert(r.ok && r.ten === 'v5.12_2026-12-24_HAC_Du_lieu_0210' && r.so_dong.KhachHang === 10 && m.c.nha);
assert(!m.files.la.rac && !m.files.goc.rac && Object.values(m.files).some(f => f.rac));
// 3. bản chép thiếu dòng → báo lỗi, email, KHÔNG dọn bản cũ
m = moi({ lech: true }); m.files.cu = m.F('cu', 'v5.12_2020-01-01_HAC_Du_lieu', 1); m.files.cu.mo = 'HAC_SAO_LUU';
let k = m.c.saoLuu_('dem'); assert(!k.ok && /NhatKy/.test(k.error) && m.mail.length === 1 && !m.files.cu.rac && !m.props.SL_CUOI && m.props.SL_LOI);
// 4. Drive lỗi → vẫn nhả khoá
m = moi({ hong: true }); k = m.c.saoLuu_('dem'); assert(!k.ok && m.c.nha && m.mail.length === 1);
// 5. bật 2 lần chỉ có 1 lịch hẹn; info đọc được
m = moi(); m.c.batSaoLuu(); m.c.batSaoLuu(); assert.strictEqual(m.trig().length, 1);
const inf = JSON.parse(m.c.doGet({ parameter: { token: 't', action: 'sao_luu_info' } })); assert(inf.ok && inf.hen_gio && inf.so_ban === 2 && !inf.loi);
console.log('OK');
