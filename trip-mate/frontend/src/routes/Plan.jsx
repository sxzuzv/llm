import { useState } from 'react';
import { api } from '../api.js';
import NavBar from "./NavBar";


function Plan() {
    const [request, setRequest] = useState('');
    const [plan, setPlan] = useState(null);
    const [loading, setLoading] = useState(false);

    async function send(e) {
        e.preventDefault();
        setLoading(true);

        const data = await api('/api/plan', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({request: request})
        });

        setPlan(data);
        setLoading(false);
    }

    return (
        <>
            <NavBar />
            <div className='container'>
                <h1>AI 일정</h1>
                <form action="" onSubmit={ send }>
                    <input 
                        type="text" 
                        value={ request } 
                        onChange={(e) => { setRequest(e.target.value) }} 
                    />
                    <button disabled={ loading }>{ loading ? '고민하는 중 . . .' : '제출' }</button>
                </form>

                {/* 화면에 추천 일정 출력 */}
                { plan && (
                    <div>
                        <h2>{ plan.title }</h2>
                        { plan.days.map((day) => (
                            <div key={ day.day }>
                                <h3>{ day.day }일 차</h3>
                                { day.stops.map((stop) => (
                                    <p key={ stop.contentid }>{ stop.title } : { stop.time } : { stop.reason }</p>
                                ))}
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </>
    );
}

export default Plan;

