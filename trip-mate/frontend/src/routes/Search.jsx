import { useState } from 'react'

import { api } from '../api.js'

import NavBar from './NavBar.jsx'
import PlaceCard from './PlaceCard.jsx';


function Search() {
    const [query, setQuery] = useState('');
    const [places, setPlaces] = useState(null); // null: 아직 검색 안 함
    const [loading, setLoading] = useState(false);
    const [error, setError] = useState('');
    const [pending, setPending] = useState(() => new Set()); // 하트 요청 중인 장소(contentid)

    async function send(e) {
        e.preventDefault();
        const keyword = query.trim();
        if (!keyword) return;

        setLoading(true);
        setError('');
        try {
            // encodeURIComponent: 한글 · 공백 · &, ? 가 주소를 깨지 않게 바꿔 준다
            const data = await api('/api/places/similar?q=' + encodeURIComponent(keyword));
            setPlaces(data);
        } catch (err) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }

    // 한 장소의 좋아요 상태만 바꾼다
    function patchPlace(contentid, changes) {
        setPlaces((current) =>
            current && current.map((p) => (p.contentid === contentid ? { ...p, ...changes } : p)),
        );
    }

    // 하트를 누르면 서버 응답을 기다리지 않고 화면부터 바꾼다. 실패하면 원래대로 돌린다.
    async function toggleLike(place) {
        const id = place.contentid;
        if (pending.has(id)) return; // 같은 장소를 연달아 누르는 것을 막는다
        setPending((set) => new Set(set).add(id));
        setError('');

        const before = { liked: place.liked, like_count: place.like_count };
        patchPlace(id, {
            liked: !before.liked,
            like_count: before.like_count + (before.liked ? -1 : 1),
        });

        try {
            const result = await api(`/api/places/${id}/like`, { method: 'POST' });
            patchPlace(id, { liked: result.liked, like_count: result.like_count });
        } catch (err) {
            patchPlace(id, before);
            setError(err.message);
        } finally {
            setPending((set) => {
                const next = new Set(set);
                next.delete(id);
                return next;
            });
        }
    }

    return (
        <>
            <NavBar />
            <main className='container py-4'>
                <h1>유사도 기반 검색</h1>
                <form onSubmit={ send } className='d-flex gap-2 my-3'>
                    <input
                        type='text'
                        className='form-control'
                        placeholder='예: 한적하게 산책하기 좋은 곳'
                        value={ query }
                        onChange={(e) => { setQuery(e.target.value) }}
                    />
                    <button className='btn btn-primary text-nowrap' disabled={ loading }>찾기</button>
                </form>

                {loading && (
                    <div className='text-center py-5'>
                        <div className='spinner-border text-secondary' role='status'>
                            <span className='visually-hidden'>불러오는 중...</span>
                        </div>
                    </div>
                )}

                {error && (
                    <div className='alert alert-secondary' role='alert'>
                        <i className='bi bi-exclamation-circle me-2'></i>
                        {error}
                    </div>
                )}

                {!loading && places && places.length === 0 && (
                    <p className='text-center text-muted py-5'>
                        검색된 결과가 없어요. 다른 문장으로 검색해주세요.
                    </p>
                )}

                {!loading && places && places.length > 0 && (
                    <div className='row row-cols-1 row-cols-md-2 row-cols-lg-3 g-4'>
                        {places.map((place) => (
                            <div className='col' key={ place.contentid }>
                                <PlaceCard place={ place } onToggleLike={ toggleLike } />
                            </div>
                        ))}
                    </div>
                )}
            </main>
        </>
    );
}

export default Search;
