/**
 * Hoàng Anh Coaching v5.12 (2026-12-24) — database riêng trên Google Sheets (miễn phí), đứng tên Gmail của anh.
 *
 * CÁCH CÀI (1 lần, ~5 phút):
 *  1. Vào sheets.new bằng Gmail cá nhân → đặt tên "Hoàng Anh Coaching · Dữ liệu".
 *  2. Tiện ích mở rộng → Apps Script → xoá hết code mẫu → dán toàn bộ file này → Lưu.
 *  3. Chọn hàm caiDat → Chạy → cấp quyền (Google hỏi quyền Sheets + Drive) → mở Nhật ký thực thi,
 *     chép dòng SHEETS_TOKEN = ... vào Secrets của web.
 *  4. Triển khai → Tùy chọn triển khai mới → Loại: Ứng dụng web
 *     · Thực thi với tư cách: Tôi · Ai có quyền truy cập: Bất kỳ ai → Triển khai → chép URL (…/exec) vào
 *     SHEETS_WEBAPP_URL trong Secrets.
 *  ("Bất kỳ ai" chỉ là ai cũng GỌI được URL; không có TOKEN thì không đọc / ghi được gì.)
 *
 * Web app nhận:
 *   POST {token, action:"append", sheet, row:{...}}   → ghi thêm 1 dòng (tự tạo cột)
 *   GET  ?token&action=read&sheet=...                  → toàn bộ dòng của 1 sheet dạng JSON
 *   POST {token, action:"upload", files:[{name,data}]} → lưu ảnh JPEG vào thư mục Drive riêng, trả id
 *   GET  ?token&action=images&ids=a,b                   → {id: base64} (chỉ ảnh trong thư mục riêng)
 *   POST {token, action:"mail", subject, html}         → v4.2: gửi email báo cáo về CHÍNH Gmail chủ script (không gửi người khác)
 *   GET  ?token&action=mail_info                       → {email, con_lai} — kiểm tra đã bật gửi mail chưa
 *
 * v4.2 — CẬP NHẬT ĐỂ GỬI EMAIL: dán đè toàn bộ file này → Lưu → chạy hàm thuMail 1 lần (Google hỏi thêm quyền
 *   "Gửi email thay mặt bạn" → Cho phép) → Triển khai → Quản lý các lần triển khai → ✏️ → Phiên bản: Phiên bản mới
 *   → Triển khai. (URL …/exec giữ nguyên, không phải sửa Secrets.)
 *
 *   POST {token, action:"sao_luu"}                     → v5.12: sao lưu ngay, trả {ten, so_dong}
 *   GET  ?token&action=sao_luu_info                    → v5.12: lần sao lưu gần nhất, số bản đang giữ, đã hẹn giờ chưa
 *
 * v5.12 — BẬT SAO LƯU TỰ ĐỘNG: dán đè toàn bộ file này → Lưu → chạy hàm batSaoLuu 1 lần (cấp quyền) → Triển khai →
 *   Quản lý các lần triển khai → ✏️ → Phiên bản mới → Triển khai. Mỗi ngày khoảng 2–3 giờ sáng Google tự chép cả file dữ liệu
 *   vào thư mục Drive riêng "HAC Sao lưu". Giữ mọi bản của 14 ngày gần nhất + bản đầu tiên của 6 tháng gần nhất.
 */

const SHEETS = ['KhachHang', 'TaiKhoan', 'LichHen', 'CanNang', 'SoDo', 'Anh', 'GiaoAn', 'NhatKy', 'DinhDuong', 'HangCho'];
const COLS = ['thoi_gian', 'khoa', 'ma_kh', 'nguoi', 'du_lieu'];

function token_() { return PropertiesService.getScriptProperties().getProperty('TOKEN'); }

function json_(obj) {
  return ContentService.createTextOutput(JSON.stringify(obj)).setMimeType(ContentService.MimeType.JSON);
}

function doPost(e) {
  try {
    const b = JSON.parse(e.postData.contents);
    if (!token_() || b.token !== token_()) return json_({ ok: false, error: 'sai token' });
    if (b.action === 'upload') {
      const f = folder_();
      const ids = (b.files || []).map(function (x) {
        return f.createFile(Utilities.newBlob(Utilities.base64Decode(x.data), 'image/jpeg', String(x.name || 'anh.jpg'))).getId();
      });
      return json_({ ok: true, ids: ids });
    }
    if (b.action === 'mail') {
      const to = nguoiNhan_();
      MailApp.sendEmail({ to: to, subject: String(b.subject || 'Báo cáo').slice(0, 200), htmlBody: String(b.html || '').slice(0, 400000),
                          name: 'Hoàng Anh Coaching' });
      return json_({ ok: true, to: to });
    }
    if (b.action === 'sao_luu') return json_(saoLuu_('tay'));
    if (b.action !== 'append' || SHEETS.indexOf(b.sheet) === -1) return json_({ ok: false, error: 'yêu cầu không hợp lệ' });
    const lock = LockService.getScriptLock();
    lock.waitLock(20000);
    try {
      const sh = sheet_(b.sheet);
      const r = b.row || {};
      sh.appendRow(COLS.map(function (c) { return r[c] === undefined || r[c] === null ? '' : String(r[c]); }));
    } finally {
      lock.releaseLock();
    }
    return json_({ ok: true });
  } catch (err) {
    return json_({ ok: false, error: String(err) });
  }
}

function doGet(e) {
  const p = e.parameter || {};
  if (!token_() || p.token !== token_()) return json_({ ok: false, error: 'sai token' });
  if (p.action === 'images') {
    const out = {};
    String(p.ids || '').split(',').filter(String).slice(0, 20).forEach(function (id) {
      try {
        const f = DriveApp.getFileById(id);
        if (inFolder_(f)) out[id] = Utilities.base64Encode(f.getBlob().getBytes());
      } catch (err) { /* ảnh đã xoá */ }
    });
    return json_({ ok: true, images: out });
  }
  if (p.action === 'mail_info') {
    return json_({ ok: true, email: nguoiNhan_(), con_lai: MailApp.getRemainingDailyQuota() });
  }
  if (p.action === 'sao_luu_info') return json_(saoLuuInfo_());
  if (p.action !== 'read' || SHEETS.indexOf(p.sheet) === -1) return json_({ ok: false, error: 'yêu cầu không hợp lệ' });
  const sh = sheet_(p.sheet);
  if (sh.getLastRow() < 2) return json_({ ok: true, rows: [] });
  const v = sh.getRange(2, 1, sh.getLastRow() - 1, COLS.length).getDisplayValues();
  return json_({ ok: true, rows: v.map(function (r) { const o = {}; COLS.forEach(function (c, i) { o[c] = r[i]; }); return o; }) });
}

/** Email nhận báo cáo: Gmail chủ script (đổi được bằng Thuộc tính tập lệnh EMAIL_NHAN). */
function nguoiNhan_() {
  return PropertiesService.getScriptProperties().getProperty('EMAIL_NHAN') || Session.getEffectiveUser().getEmail();
}

/** CHẠY 1 LẦN sau khi cập nhật v4.2: cấp quyền gửi mail + gửi thử 1 email về Gmail của anh. */
function thuMail() {
  MailApp.sendEmail(nguoiNhan_(), 'Hoàng Anh Coaching · đã bật email báo cáo ✅',
                    'Từ giờ web gửi báo cáo buổi tập và tổng kết ngày về địa chỉ này. Còn ' + MailApp.getRemainingDailyQuota() + ' email hôm nay.');
  Logger.log('Đã gửi thử tới ' + nguoiNhan_());
}

function sheet_(name) {
  const ss = SpreadsheetApp.getActive();
  let sh = ss.getSheetByName(name);
  if (!sh) sh = ss.insertSheet(name);
  if (sh.getLastRow() === 0) {
    sh.getRange(1, 1, 1, COLS.length).setValues([COLS]).setFontWeight('bold').setBackground('#1F1F1F').setFontColor('#C8A24A');
    sh.setFrozenRows(1);
    sh.getRange('A:E').setNumberFormat('@');          // giữ nguyên chữ — Sheets không tự đổi SĐT / ngày
  }
  return sh;
}

function folder_() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('FOLDER_ID');
  if (id) { try { return DriveApp.getFolderById(id); } catch (err) { /* thư mục bị xoá → tạo lại */ } }
  const f = DriveApp.createFolder('Hoàng Anh Coaching · Ảnh khách');
  props.setProperty('FOLDER_ID', f.getId());
  return f;
}

function inFolder_(file) {
  const fid = folder_().getId();
  const it = file.getParents();
  while (it.hasNext()) { if (it.next().getId() === fid) return true; }
  return false;
}

/** CHẠY 1 LẦN: tạo TOKEN, các sheet, thư mục ảnh; in TOKEN ra Nhật ký thực thi. */
function caiDat() {
  const props = PropertiesService.getScriptProperties();
  let t = props.getProperty('TOKEN');
  if (!t) {
    t = Utilities.getUuid().replace(/-/g, '') + Utilities.getUuid().replace(/-/g, '').slice(0, 8);
    props.setProperty('TOKEN', t);
  }
  SHEETS.forEach(sheet_);
  const ss = SpreadsheetApp.getActive();
  const dau = ss.getSheets()[0];
  if (SHEETS.indexOf(dau.getName()) === -1 && dau.getLastRow() === 0) ss.deleteSheet(dau);
  Logger.log('Thư mục ảnh: ' + folder_().getUrl());
  Logger.log('SHEETS_TOKEN = ' + t);
}

/** Đổi TOKEN (khi nghi bị lộ) — nhớ cập nhật lại Secrets của web. */
function doiToken() {
  PropertiesService.getScriptProperties().deleteProperty('TOKEN');
  caiDat();
}

// ================================================================== v5.12 — SAO LƯU
const SL_BAN = 'v5.12';
const SL_NHAN = 'HAC_SAO_LUU';                        // ghi ở phần mô tả file: chỉ file có nhãn này mới được dọn
const SL_MAU = /^v[\d.]+_(\d{4}-\d{2}-\d{2})_HAC_Du_lieu(_\d{4})?$/;
const SL_NGAY = 14, SL_THANG = 6;

/** Chọn bản cần dọn. ds: [{id, ngay:'YYYY-MM-DD', luc:số}] → mảng id. Hàm thuần, có kiểm thử. */
function chonXoa_(ds) {
  const giu = {};
  const ngay = ds.map(function (x) { return x.ngay; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort().reverse();
  const gan = ngay.slice(0, SL_NGAY);
  ds.forEach(function (x) { if (gan.indexOf(x.ngay) !== -1) giu[x.id] = 1; });
  const dau = {};                                      // bản đầu tiên của từng tháng
  ds.forEach(function (x) {
    const t = x.ngay.slice(0, 7);
    if (!dau[t] || x.ngay < dau[t].ngay || (x.ngay === dau[t].ngay && x.luc < dau[t].luc)) dau[t] = x;
  });
  Object.keys(dau).sort().reverse().slice(0, SL_THANG).forEach(function (t) { giu[dau[t].id] = 1; });
  return ds.filter(function (x) { return !giu[x.id]; }).map(function (x) { return x.id; });
}

function demDong_(ss) {
  const o = {};
  SHEETS.forEach(function (n) { const sh = ss.getSheetByName(n); o[n] = sh ? Math.max(0, sh.getLastRow() - 1) : 0; });
  return o;
}

function thuMucSaoLuu_() {
  const props = PropertiesService.getScriptProperties();
  const id = props.getProperty('SL_FOLDER_ID');
  if (id) { try { const f = DriveApp.getFolderById(id); if (!f.isTrashed()) return f; } catch (err) { /* bị xoá → tạo lại */ } }
  const f = DriveApp.createFolder('HAC Sao lưu');
  props.setProperty('SL_FOLDER_ID', f.getId());
  return f;
}

function cacBan_() {
  const it = thuMucSaoLuu_().getFiles(), ds = [];
  while (it.hasNext()) {
    const f = it.next(), m = SL_MAU.exec(f.getName());
    if (m && f.getDescription() === SL_NHAN) ds.push({ id: f.getId(), ngay: m[1], luc: f.getDateCreated().getTime() });
  }
  return ds;
}

/** Chép cả file dữ liệu → mở bản chép đếm lại số dòng từng bảng → khớp mới tính là xong, rồi mới dọn bản cũ. */
function saoLuu_(kieu) {
  const props = PropertiesService.getScriptProperties();
  const luc = Utilities.formatDate(new Date(), 'Asia/Ho_Chi_Minh', 'yyyy-MM-dd HH:mm');
  try {
    const ss = SpreadsheetApp.getActive();
    const ten = SL_BAN + '_' + luc.slice(0, 10) + '_HAC_Du_lieu' + (kieu === 'tay' ? '_' + luc.slice(11).replace(':', '') : '');
    const lock = LockService.getScriptLock();
    lock.waitLock(30000);
    let goc, ban;
    try {
      SpreadsheetApp.flush();
      goc = demDong_(ss);
      ban = DriveApp.getFileById(ss.getId()).makeCopy(ten, thuMucSaoLuu_());
    } finally {
      lock.releaseLock();
    }
    const chep = demDong_(SpreadsheetApp.openById(ban.getId()));
    SHEETS.forEach(function (n) { if (goc[n] !== chep[n]) throw new Error('bảng ' + n + ': gốc ' + goc[n] + ' dòng, bản chép ' + chep[n]); });
    ban.setDescription(SL_NHAN);
    chonXoa_(cacBan_()).forEach(function (id) { DriveApp.getFileById(id).setTrashed(true); });
    const kq = { ok: true, luc: luc, ten: ten, so_dong: goc };
    props.setProperty('SL_CUOI', JSON.stringify(kq));
    props.deleteProperty('SL_LOI');
    return kq;
  } catch (err) {
    const loi = String(err && err.message || err);
    props.setProperty('SL_LOI', luc + ' · ' + loi);
    try {
      MailApp.sendEmail(nguoiNhan_(), 'Hoàng Anh Coaching · SAO LƯU LỖI ' + luc,
                        'Lần sao lưu ' + luc + ' chưa thành công: ' + loi + '\nDữ liệu gốc không bị ảnh hưởng. Mở app → Công cụ → Sao lưu dữ liệu → bấm Sao lưu ngay để thử lại.');
    } catch (e2) { /* hết hạn mức mail — lỗi vẫn hiện trong app */ }
    return { ok: false, error: loi };
  }
}

/** Google gọi hàm này mỗi đêm. */
function saoLuuDem() { saoLuu_('dem'); }

function saoLuuInfo_() {
  const props = PropertiesService.getScriptProperties();
  let cuoi = null;
  try { cuoi = JSON.parse(props.getProperty('SL_CUOI') || 'null'); } catch (err) { /* chưa có */ }
  const ds = cacBan_();
  return { ok: true, cuoi: cuoi, loi: props.getProperty('SL_LOI') || '', so_ban: ds.length, thu_muc: thuMucSaoLuu_().getUrl(),
           hen_gio: ScriptApp.getProjectTriggers().some(function (t) { return t.getHandlerFunction() === 'saoLuuDem'; }) };
}

/** CHẠY 1 LẦN: hẹn giờ sao lưu mỗi đêm + sao lưu thử ngay. Chạy lại cũng không tạo hai lịch hẹn. */
function batSaoLuu() {
  ScriptApp.getProjectTriggers().forEach(function (t) { if (t.getHandlerFunction() === 'saoLuuDem') ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('saoLuuDem').timeBased().everyDays(1).atHour(2).inTimezone('Asia/Ho_Chi_Minh').create();
  const kq = saoLuu_('dem');
  Logger.log(kq.ok ? 'Đã bật sao lưu mỗi đêm. Bản thử: ' + kq.ten + ' · ' + thuMucSaoLuu_().getUrl() : 'LỖI: ' + kq.error);
}
