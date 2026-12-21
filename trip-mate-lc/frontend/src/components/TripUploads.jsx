import { useEffect, useRef, useState } from 'react'
import { addBooking, getBookings, getUploads, uploadFile } from '../api.js'

// 서버(backend/routers/uploads.py)의 한도와 같다. 큰 파일은 올리기 전에 알려 준다
const MAX_BYTES = 10 * 1024 * 1024
const MAX_IMAGE_BYTES = 5 * 1024 * 1024

function checkFile(file) {
  const isPdf = file.type === 'application/pdf' || file.name.toLowerCase().endsWith('.pdf')
  if (file.size > MAX_BYTES) return '파일이 너무 큽니다. 10MB 이하로 올려 주세요.'
  if (!isPdf && file.size > MAX_IMAGE_BYTES) return '사진이 너무 큽니다. 5MB 이하로 올려 주세요.'
  return ''
}

// 올리기 결과를 알려 주는 글. 여행 기간과 날짜가 다른 예약은 따로 노란 상자로 묻는다
function resultMessage(result) {
  if (result.kind === '안내 문서') {
    return { type: 'success', text: `${result.file_name} ${result.pages}쪽을 저장했습니다. 채팅에서 물어보세요` }
  }
  if (result.kind === '예약 확인서') {
    if (result.in_trip === false) return null
    return { type: 'success', text: `예약을 일정에 넣었습니다: ${result.booking.title}` }
  }
  if (result.kind === '관련 없음') {
    return { type: 'secondary', text: '여행 서류가 아닙니다' }
  }
  return { type: 'secondary', text: '글자를 읽을 수 없는 파일이라 저장하지 못했습니다. 글자가 선택되는 PDF로 올려 주세요' }
}

export default function TripUploads({ tripId }) {
  const [files, setFiles] = useState([])
  const [bookings, setBookings] = useState([])
  const [pending, setPending] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState(null)
  const [error, setError] = useState('')
  const [reload, setReload] = useState(0)
  const inputRef = useRef(null)

  // 화면을 열 때와 올린 뒤(reload가 바뀔 때) 서류 목록을 다시 불러온다
  useEffect(() => {
    let cancelled = false
    Promise.all([getUploads(tripId), getBookings(tripId)])
      .then(([uploads, bookingList]) => {
        if (cancelled) return
        setFiles(uploads)
        setBookings(bookingList)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [tripId, reload])

  async function onPick(e) {
    const file = e.target.files[0]
    e.target.value = '' // 같은 파일을 다시 골라도 반응하게
    if (!file) return

    setMessage(null)
    setError('')
    setPending(null)

    const problem = checkFile(file)
    if (problem) {
      setError(problem)
      return
    }

    setUploading(true)
    try {
      const result = await uploadFile(tripId, file)
      setMessage(resultMessage(result))
      if (result.kind === '예약 확인서' && result.in_trip === false) {
        setPending(result.booking)
      }
      setReload((r) => r + 1)
    } catch (err) {
      setError(err.message)
    } finally {
      setUploading(false)
    }
  }

  async function onForceAdd() {
    setError('')
    try {
      const { saved } = await addBooking(tripId, pending)
      setMessage(
        saved
          ? { type: 'success', text: `예약을 일정에 넣었습니다: ${pending.title}` }
          : { type: 'secondary', text: '이미 같은 예약이 있습니다' }
      )
      setPending(null)
      setReload((r) => r + 1)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <div className="card mt-3">
      <div className="card-header">
        <i className="bi bi-file-earmark-pdf me-2"></i>여행 서류
      </div>
      <div className="card-body">
        <input
          ref={inputRef}
          type="file"
          accept="application/pdf,.pdf,image/jpeg,image/png,image/webp,image/gif"
          className="d-none"
          onChange={onPick}
        />
        <button className="btn btn-outline-primary" disabled={uploading} onClick={() => inputRef.current.click()}>
          여행 서류 올리기
        </button>
        {uploading && <span className="ms-2 text-muted">읽는 중…</span>}
        <div className="form-text">예약 확인서 · 안내 문서(PDF), 예약 확인서 사진</div>

        {message && <div className={'alert alert-' + message.type + ' mt-3 mb-0'}>{message.text}</div>}
        {pending && (
          <div className="alert alert-warning mt-3 mb-0">
            <div className="fw-bold">여행 기간과 날짜가 다릅니다</div>
            <div>
              {pending.title} · {pending.start}
            </div>
            <div className="mt-2">
              <button className="btn btn-sm btn-warning me-2" onClick={onForceAdd}>
                그래도 넣기
              </button>
              <button className="btn btn-sm btn-outline-secondary" onClick={() => setPending(null)}>
                취소
              </button>
            </div>
          </div>
        )}
        {error && <div className="alert alert-danger mt-3 mb-0">{error}</div>}

        {bookings.length > 0 && (
          <ul className="list-group mt-3">
            {bookings.map((b, i) => (
              <li className="list-group-item" key={i}>
                <span className="badge text-bg-primary me-2">{b.kind}</span>
                <strong>{b.title}</strong>
                <div className="small text-muted">
                  {b.start}
                  {b.end && ` ~ ${b.end}`}
                  {b.location && ` · ${b.location}`}
                </div>
              </li>
            ))}
          </ul>
        )}

        {files.length > 0 && (
          <ul className="list-group mt-3">
            {files.map((f) => (
              <li className="list-group-item" key={f.file_name}>
                <i className="bi bi-file-earmark-text me-2"></i>
                {f.file_name}
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  )
}
