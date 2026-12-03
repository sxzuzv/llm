import { useState } from 'react';
import { planStream } from '../api.js';
import NavBar from "./NavBar";
import SavePlan from "./SavePlan";


function Plan() {
    const [request, setRequest] = useState('');
    const [plan, setPlan] = useState(null);
    const [keywords, setKeywords] = useState([]);
    const [loading, setLoading] = useState(false);

    async function send(e) {
        e.preventDefault();

        setLoading(true);
        setPlan(null);

        const data = await planStream(
            request, (keyword) => {
                return setKeywords((prev) => { return [...prev, keyword] });
            }
        );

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

                {/* 키워드 출력 */}
                { loading && (
                        <div>
                            { keywords.map((keyword, index) => {
                                return <p key={ index }>{ keyword} 찾는 중 . .</p>
                            })}
                        </div>
                    )
                }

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

                {/* 추천 일정을 내 일정에 저장 */}
                { plan && <SavePlan key={ plan.title } plan={ plan } /> }
            </div>
        </>
    );
}

export default Plan;

