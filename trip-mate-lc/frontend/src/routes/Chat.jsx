import { useState } from 'react'
import { chatStream } from '../api.js'
import '../chat.css'

function Chat() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [threadId, setThreadId] = useState(() => { return crypto.randomUUID() });

  async function send(e) {
    e.preventDefault()
    const question = { role: 'user', content: input }
    const answer = { role: 'assistant', content: '' }
    const history = [...messages, question]
    const sendMessages = history.map((m) => ({ role: m.role, content: m.content }))
    setMessages([...history, answer])
    setInput('')

    await chatStream(input, threadId, (text) => {
        setMessages((prev) => {
          const last = prev[prev.length - 1]
          const updated = { ...last, content: last.content + text }
          return [...prev.slice(0, -1), updated]
        })
      },
      (sources) => {
        setMessages((prev) => {
          const last = prev[prev.length - 1]
          return [...prev.slice(0, -1), { ...last, sources }]
        })
      }
    )
  }

  return (
    <div className='container py-4'>
      <h1 className="h3 mb-3">
        <i className="bi bi-chat-dots me-2"></i>여행 도우미
      </h1>
      <form className="input-group mb-4" action="" onSubmit={send}>
        <input className="form-control" type="text" value={input} onChange={(e) => { setInput(e.target.value) }}/>
        <button className="btn btn-primary">보내기</button>
      </form>
      {messages.map((message, index) => {
        const sources = message.sources || []
        return (
          <div key={index} className={'chat-row ' + message.role}>
            <div className="chat-bubble">{message.content}</div>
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
    </div>
  )
}

export default Chat
