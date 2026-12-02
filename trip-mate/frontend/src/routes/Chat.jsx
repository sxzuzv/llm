import { useState } from 'react';
import { chatStream } from '../api.js';
import NavBar from './NavBar.jsx';


function Chat() {
    const [messages, setMessages] = useState([]);
    const [input, setInput] = useState('');

    async function send(e) {
        e.preventDefault();

        if (!input.trim()) return;

        // (1) 사용자 입력 표시
        const question = { role: 'user', content: input };
        const answer = { role: 'assistant', content: '' };
        const history = [...messages, question];
        setMessages([...history, answer]);
        setInput('');

        // (2) 요청 보내고, 조각이 올 때마다 마지막 칸에 이어 붙이기
        await chatStream(history, (text) => {
            setMessages((prev) => {
                const last = prev[prev.length - 1];
                const updated = { ...last, content: last.content + text };
                return [...prev.slice(0, -1), updated];
            });
        });
    }

    return (
        <>
            <NavBar />
            <div>
                <h1>여행 도우미</h1>
                <form action="" onSubmit={ send }>
                    <input type="text" value={ input } onChange={(e) => { setInput(e.target.value) }}/>
                    <button>질문하기</button>
                </form>
                { messages.map((message, index) => {
                    return <p key={index}>{message.role} : {message.content}</p>
                })}
            </div>
        </>
    );
}

export default Chat