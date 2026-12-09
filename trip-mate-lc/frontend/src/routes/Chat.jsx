import { useState } from 'react'
import { chatStream } from '../api.js'

function Chat() {
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')

  async function send(e) {
    e.preventDefault()
    const question = { role: 'user', content: input }
    const answer = { role: 'assistant', content: '' }
    const history = [...messages, question]
    setMessages([...history, answer])
    setInput('')

    await chatStream(history, (text) => {
      setMessages((prev) => {
        const last = prev[prev.length - 1]
        const updated = { ...last, content: last.content + text }
        return [...prev.slice(0, -1), updated]
      })
    })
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
        return (
          <div key={index} className={message.role === 'user' ? 'text-end' : ''}>
            <p className={message.role === 'user' ? 'd-inline-block p-2 rounded bg-primary text-white' : 'd-inline-block p-2 rounded bg-light'}>{message.content}</p>
          </div>
        )
      }) }
    </div>
  )
}

export default Chat
