import { useEffect, useRef, useState } from 'react'
import { chatStream, getChatHistory } from '../api.js'
import '../chat.css'

export default function TripChat({ tripId, onDone }) {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [error, setError] = useState('')
  const bottomRef = useRef(null)

  // 화면을 열면 이 일정의 이전 대화를 불러온다(일정이 바뀌면 key 때문에 새로 만들어진다)
  useEffect(() => {
    let cancelled = false
    getChatHistory(tripId)
      .then((history) => {
        if (!cancelled) setMessages(history)
      })
      .catch((err) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [tripId])

  // 새 글이 오면 맨 아래로
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: 'end' })
  }, [messages])

  // 맨 아래(지금 쓰이고 있는) 말풍선만 바꾼다
  function updateLast(change) {
    setMessages((prev) => {
      const last = prev[prev.length - 1]
      return [...prev.slice(0, -1), change(last)]
    })
  }

  async function send(e) {
    e.preventDefault()
    if (sending || !input.trim()) return
    const question = input
    setMessages([...messages, { role: 'user', content: question }, { role: 'assistant', content: '' }])
    setInput('')
    setError('')
    setSending(true)

    try {
      await chatStream(question, tripId, (text) => {
        updateLast((last) => ({ ...last, content: last.content + text }))
      }, (sources) => {
        updateLast((last) => ({ ...last, sources: sources }))
      })
    } catch (err) {
      setError(err.message)
      // 답이 하나도 안 왔으면 빈 말풍선은 지운다
      setMessages((prev) => {
        const last = prev[prev.length - 1]
        return last && last.role === 'assistant' && !last.content ? prev.slice(0, -1) : prev
      })
    } finally {
      setSending(false)
      // 답이 도중에 끊겨도 에이전트가 일정을 이미 바꿨을 수 있으니 일정을 다시 불러온다
      onDone()
    }
  }

  return (
    <div className="card">
      <div className="card-header">
        <i className="bi bi-chat-dots me-2"></i>여행 도우미
      </div>
      <div className="card-body overflow-auto" style={{ height: 480 }}>
        {messages.length === 0 && (
          <p className="text-muted mb-0">예: "1일차에 불국사랑 첨성대를 넣어 줘"</p>
        )}
        {messages.map((message, index) => {
          const sources = message.sources || []
          return (
            <div key={index} className={'chat-row ' + message.role}>
              <div className="chat-bubble">{message.content || (sending && '…')}</div>
              {sources.length > 0 && (
                <details className="chat-quote">
                  <summary>
                    <span className="quote-first">“{sources[0]}”</span>
                    {sources.length > 1 && <span className="quote-more">외 {sources.length - 1}건</span>}
                    <i className="bi bi-chevron-down quote-arrow"></i>
                  </summary>
                  <ul>
                    {sources.map((source) => (
                      <li key={source}>{source}</li>
                    ))}
                  </ul>
                </details>
              )}
            </div>
          )
        })}
        <div ref={bottomRef}></div>
      </div>
      {error && <div className="alert alert-danger rounded-0 mb-0 py-2">{error}</div>}
      <form className="card-footer input-group" onSubmit={send}>
        <input className="form-control" type="text" value={input} disabled={sending} onChange={(e) => setInput(e.target.value)} />
        <button className="btn btn-primary" disabled={sending || !input.trim()}>
          {sending ? '보내는 중...' : '보내기'}
        </button>
      </form>
    </div>
  )
}
