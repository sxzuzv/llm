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
        setMessages([...messages, question]); // 질문 쌓기
        setInput('');   // 입력값 초기화

        // (2) 요청 보내기
        const text = await chatStream([question]);

        // (3) 응답 표시
        const answer = {role: 'assistant', content: text}
        setMessages([...messages, answer]); // 응답 쌓기
    }

    return (
        <div>
            <NavBar />
            <h1>여행 도우미</h1>
            <form action="" onSubmit={ send }>
                <input type="text" value={ input } onChange={(e) => { setInput(e.target.value) }}/>
                <button>질문하기</button>
            </form>
            { messages.map((message, index) => {
                return <p key={index}>{message.role} : {message.content}</p>
            })}
        </div>
    );
}

export default Chat