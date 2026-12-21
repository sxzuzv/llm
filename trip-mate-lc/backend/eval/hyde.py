"""HyDE 실험 — 질문에 답하는 글을 모델이 먼저 쓰고, 그 글로 검색하면 점수가 오르는지 본다.

HyDE(가짜 답으로 검색): 짧은 질문보다 '답처럼 생긴 글'이 정답 글과 벡터가 더 가까울 수 있다는 아이디어.
실행: backend 폴더에서 `uv run python eval/hyde.py` (질문마다 모델을 부르므로 시간 · 비용이 든다)
"""
import json
import sys
from pathlib import Path

EVAL_DIR = Path(__file__).resolve().parent
sys.path.append(str(EVAL_DIR.parent))  # backend 폴더에서 ai를 찾게

from ai.llm import model
from ai.store import document_store

eval_set = json.loads((EVAL_DIR / 'doc_eval.json').read_text(encoding='utf-8'))

correct = 0
wrong_questions = []

for item in eval_set:
    question = item['question']

    # 질문으로 장소 소개 글을 먼저 쓴다
    prompt = f'다음 질문에 답하는 장소 소개 글을 세 문장으로 써 줘. 글만 써.\n질문: {question}'
    fake_answer = model.invoke(prompt).text

    # 쓴 글로 글 검색 다섯 개
    documents = document_store.similarity_search(fake_answer, k=5)

    rank = 0
    for position, document in enumerate(documents, start=1):
        if document.metadata['id'] in item['answer_ids']:
            rank = position
            break

    if rank > 0:
        correct += 1
        print(f'{rank}위  {question}')
    else:
        wrong_questions.append(question)
        print(f'없음  {question}')
        print('  쓴 글:', fake_answer)

print(f'\n{len(eval_set)}개 중 {correct}개')
print('못 찾은 질문:')
for question in wrong_questions:
    print('-', question)
