import unicodedata
import unittest

from approval import APPROVE, REJECT, UNCLEAR, describe, judge


class JudgeTest(unittest.TestCase):
    def check(self, texts, expected):
        for text in texts:
            with self.subTest(text=text):
                self.assertEqual(judge(text), expected)

    def test_approve(self):
        self.check([
            '승인', '승인!', '승인.', ' 승 인 ', '승인해', '승인해줘', '승인합니다',
            '네, 승인할게요', '진행해도 돼', '진행해주세요', '좋아 만들어', '만들어줘',
            '응 등록해', 'OK 진행해', '이대로 진행해',
            unicodedata.normalize('NFD', '승인'),
        ], APPROVE)

    def test_reject(self):
        self.check([
            '아니', '취소', '거절', '하지마', '하지 마!', '승인 안 해', '승인하지 않을게',
            '승인 취소', '아니 승인하지마', '불승인', '만들지 마', '진행하면 안 돼',
            '아니, 제목을 바꿔줘', 'No',
        ], REJECT)

    def test_unclear(self):
        self.check([
            '음', '글쎄', '', '...', '👍', '네', '좋아', '승인?', '진행해도 돼?',
            '승인하면 어떻게 돼', '승인 전에 제목 바꿔줘', '제목 바꾸고 만들어줘',
            '나중에 진행해', '승인할까 말까',
        ], UNCLEAR)


class DescribeTest(unittest.TestCase):
    def test_one_line(self):
        request = {'name': 'comment_issue', 'args': {'number': 3, 'body': '첫 줄\n둘째 줄'}}
        self.assertEqual(describe(request), '3번 이슈에 댓글 달기: 첫 줄 둘째 줄')

    def test_long_title_is_cut(self):
        request = {'name': 'create_issue', 'args': {'title': '가' * 200, 'body': ''}}
        self.assertEqual(len(describe(request)), 100)


if __name__ == '__main__':
    unittest.main()
