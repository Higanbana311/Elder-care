// Nhập vòng tay từ file Excel (C12 → Kho vòng tay → "Nhập từ Excel").
// 1. Chọn file .xlsx trên máy (dòng 1 là tiêu đề, có cột Mã vòng và Model).
// 2. CMS đọc file, gửi #70b POST /admin/wearables/import { items, dryRun: true } → bảng xem trước: dòng nào hợp lệ, dòng nào lỗi vì sao.
// 3. Bấm "Nhập N vòng hợp lệ" → gửi lại không dryRun; dòng lỗi bỏ qua. Tải được file kết quả (thêm cột Kết quả) để sửa dòng lỗi rồi nhập lại.
// exceljs chỉ tải khi mở hộp này (thư viện nặng, không cần ở các trang khác).
import { Alert, App, Button, Modal, Space, Table, Tag, Typography, Upload } from 'antd'
import { useState } from 'react'
import { callApi } from '../../api.js'

const MAX_ROWS = 500 // khớp IMPORT_MAX ở backend
const HEADERS = { code: 'Mã vòng', model: 'Model' }
const loadExcel = () => import('exceljs').then((m) => m.default ?? m)

// Tải file về máy. Gắn thẻ <a> vào trang rồi mới bấm, và giữ link blob 1 phút: gỡ ngay sau click() thì Chrome
// chưa kịp đọc file → báo lỗi tải xuống.
function download(buffer, name) {
  const url = URL.createObjectURL(new Blob([buffer], { type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet' }))
  const a = document.createElement('a')
  a.href = url
  a.download = name
  a.style.display = 'none'
  document.body.appendChild(a)
  a.click()
  a.remove()
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}

function styleHeader(row) {
  row.font = { bold: true, color: { argb: 'FFFFFFFF' } }
  row.eachCell((c) => (c.fill = { type: 'pattern', pattern: 'solid', fgColor: { argb: 'FF1677FF' } }))
}


// Đọc sheet đầu tiên có cột "Mã vòng" + "Model" (tìm theo tiêu đề ở dòng 1, không phân biệt hoa thường) → [{ row, code, model }]
async function readFile(file) {
  const ExcelJS = await loadExcel()
  const wb = new ExcelJS.Workbook()
  await wb.xlsx.load(await file.arrayBuffer())
  const norm = (s) => String(s ?? '').trim().toLowerCase()
  for (const ws of wb.worksheets) {
    const cols = {}
    ws.getRow(1).eachCell((c, i) => {
      if (norm(c.text) === norm(HEADERS.code)) cols.code = i
      if (norm(c.text) === norm(HEADERS.model)) cols.model = i
    })
    if (!cols.code || !cols.model) continue
    const items = []
    ws.eachRow((r, n) => {
      if (n === 1) return
      const code = r.getCell(cols.code).text.trim()
      const model = r.getCell(cols.model).text.trim()
      if (code || model) items.push({ row: n, code, model })
    })
    return items
  }
  throw new Error(`Không thấy cột "${HEADERS.code}" và "${HEADERS.model}" ở dòng đầu của file.`)
}

async function downloadResult(items, fileName) {
  const ExcelJS = await loadExcel()
  const wb = new ExcelJS.Workbook()
  const ws = wb.addWorksheet('Kết quả')
  ws.columns = [
    { header: 'Dòng', key: 'row', width: 8 },
    { header: HEADERS.code, key: 'code', width: 18 },
    { header: HEADERS.model, key: 'model', width: 40 },
    { header: 'Kết quả', key: 'result', width: 45 },
  ]
  styleHeader(ws.getRow(1))
  for (const r of items) {
    const row = ws.addRow({ ...r, result: r.created ? 'Đã nhập' : r.error || 'Hợp lệ' })
    if (r.error) row.getCell('result').font = { color: { argb: 'FFCF1322' } }
  }
  download(await wb.xlsx.writeBuffer(), fileName.replace(/\.xlsx$/i, '') + '-ket-qua.xlsx')
}

export default function WearableImport({ open, onClose, onImported }) {
  const [file, setFile] = useState(null) // File đã chọn
  const [result, setResult] = useState(null) // { items, valid, invalid, created } từ #70b
  const [done, setDone] = useState(false) // đã nhập thật (không còn xem trước)
  const [busy, setBusy] = useState(false)
  const { message } = App.useApp()

  function reset() {
    setFile(null)
    setResult(null)
    setDone(false)
  }

  async function check(f) {
    setBusy(true)
    reset()
    setFile(f)
    try {
      const items = await readFile(f)
      if (items.length === 0) throw new Error('File chưa có dòng vòng tay nào')
      if (items.length > MAX_ROWS) throw new Error(`File có ${items.length} dòng — tối đa ${MAX_ROWS} dòng một lần`)
      setResult(await callApi('POST', '/admin/wearables/import', { items, dryRun: true }))
    } catch (e) {
      message.error(e.message || 'Không đọc được file Excel')
      setFile(null)
    }
    setBusy(false)
    return false // không để Upload tự gửi file lên
  }

  async function importValid() {
    setBusy(true)
    try {
      const items = result.items.map(({ row, code, model }) => ({ row, code, model }))
      const res = await callApi('POST', '/admin/wearables/import', { items })
      setResult(res)
      setDone(true)
      if (res.created) {
        message.success(`Đã nhập ${res.created} vòng tay`)
        onImported()
      }
    } catch (e) {
      message.error(e.message)
    }
    setBusy(false)
  }

  function close() {
    reset()
    onClose()
  }

  const columns = [
    { title: 'Dòng', dataIndex: 'row', width: 70 },
    { title: HEADERS.code, dataIndex: 'code', width: 140, render: (c) => c || '—' },
    { title: HEADERS.model, dataIndex: 'model', ellipsis: true, render: (m) => m || '—' },
    {
      title: 'Kết quả',
      width: 280,
      render: (_, r) =>
        r.created ? (
          <Tag color="green">Đã nhập</Tag>
        ) : r.ok ? (
          <Tag color="blue">Hợp lệ</Tag>
        ) : (
          <Typography.Text type="danger">{r.error}</Typography.Text>
        ),
    },
  ]

  const footer = (
    <Space>
      {result && (
        <Button onClick={() => downloadResult(result.items, file?.name || 'vong-tay.xlsx')}>Tải file kết quả</Button>
      )}
      {result && !done && (
        <Button onClick={reset} disabled={busy}>
          Chọn file khác
        </Button>
      )}
      {result && !done ? (
        <Button type="primary" loading={busy} disabled={!result.valid} onClick={importValid}>
          Nhập {result.valid} vòng hợp lệ
        </Button>
      ) : (
        <Button type={done ? 'primary' : 'default'} onClick={close}>
          {done ? 'Xong' : 'Đóng'}
        </Button>
      )}
    </Space>
  )

  return (
    <Modal title="Nhập vòng tay từ Excel" open={open} width={820} onCancel={close} footer={footer} destroyOnHidden>
      {!result ? (
        <>
          <Typography.Paragraph>
            Chọn file .xlsx trên máy. Dòng đầu là tiêu đề, có 2 cột <b>{HEADERS.code}</b> và <b>{HEADERS.model}</b>; từ dòng 2 mỗi vòng
            một dòng (tối đa {MAX_ROWS} dòng).
            <br />
            <Typography.Text type="secondary">
              Mã vòng 3–20 ký tự, chỉ chữ, số và dấu - · Model bắt buộc, tối đa 100 ký tự · Không trùng mã đã có trong kho.
            </Typography.Text>
          </Typography.Paragraph>
          <Upload.Dragger accept=".xlsx" maxCount={1} showUploadList={false} beforeUpload={check} disabled={busy}>
            <p className="ant-upload-drag-icon" style={{ fontSize: 40 }}>
              📄
            </p>
            <p className="ant-upload-text">{busy ? 'Đang kiểm tra file…' : 'Bấm hoặc kéo file Excel vào đây'}</p>
            <p className="ant-upload-hint">File chỉ được kiểm tra, chưa nhập vào kho cho tới khi bạn bấm Nhập.</p>
          </Upload.Dragger>
        </>
      ) : (
        <>
          <Alert
            style={{ marginBottom: 12 }}
            showIcon
            type={done ? (result.created ? 'success' : 'warning') : result.invalid ? 'warning' : 'info'}
            message={
              done
                ? `Đã nhập ${result.created} vòng${result.invalid ? ` · ${result.invalid} dòng lỗi bị bỏ qua` : ''}`
                : `${file?.name}: ${result.items.length} dòng — ${result.valid} hợp lệ, ${result.invalid} lỗi`
            }
            description={
              !done && result.invalid
                ? 'Dòng lỗi sẽ bị bỏ qua. Có thể tải file kết quả, sửa các dòng lỗi rồi nhập lại.'
                : undefined
            }
          />
          <Table
            rowKey="row"
            size="small"
            columns={columns}
            dataSource={result.items}
            pagination={result.items.length > 10 ? { pageSize: 10, showSizeChanger: false } : false}
          />
        </>
      )}
    </Modal>
  )
}
