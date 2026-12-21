"""글 검색 점수 재기 — 리랭커를 쓰기 전과 후를 비교한다.

실행: backend 폴더에서 `uv run python eval/score.py`
평가 세트(doc_eval.json)의 질문마다 정답 글이 위에서 몇 번째로 나오는지 본다.
"""
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.append(str(EVAL_DIR.parent))  # backend 폴더에서 ai를 찾게

from ai.store import document_store, reranker


def find_rank(documents, answer_ids):
    """정답 글이 처음 나오는 순위(1부터). 없으면 0."""
    for position, document in enumerate(documents, start=1):
        if document.metadata['id'] in answer_ids:
            return position
    return 0


eval_set = json.loads((EVAL_DIR / 'doc_eval.json').read_text(encoding='utf-8'))

before_correct = 0
after_correct = 0
wrong_questions = []

for item in eval_set:
    question = item['question']

    # 1차 검색 — 후보 20개
    candidates = document_store.similarity_search(question, k=20)

    # 리랭커 전 — 후보 위에서 5개를 그냥 자른다
    before_rank = find_rank(candidates[:5], item['answer_ids'])
    # 리랭커 후 — 질문과 다시 비교해 5개를 고른다
    after_rank = find_rank(reranker.compress_documents(candidates, question), item['answer_ids'])

    if before_rank > 0:
        before_correct += 1
    if after_rank > 0:
        after_correct += 1
    else:
        wrong_questions.append(question)

    print(f'전 {before_rank or "없음"} → 후 {after_rank or "없음"}  {question}')

total = len(eval_set)
print(f'\n리랭커 전: {total}개 중 {before_correct}개 · 리랭커 후: {total}개 중 {after_correct}개')
print('아직 못 찾는 질문:')
for question in wrong_questions:
    print('-', question)
