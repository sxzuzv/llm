import { expect, test } from '@playwright/test'

const API = 'http://localhost:8000'

test('찜하기를 여러 개 동시에 눌러도 찜 목록에 저장된다', async ({ page, request }) => {
  // 시작할 때 이미 찜해 둔 곳은 기억해 둔다(끝나고 건드리지 않기 위해)
  const before = await (await request.get(`${API}/api/favorites`)).json()
  const beforeIds = before.map((p) => p.contentid)

  try {
    await page.goto('/places')
    const hearts = page.getByRole('button', { name: '찜하기' })
    await expect(hearts.first()).toBeVisible()

    // 아직 찜 안 한 하트 5개를 서버 응답을 기다리지 않고 빠르게 연달아 누른다
    // (누르면 바로 '찜 취소'로 바뀌므로 매번 맨 앞의 '찜하기'를 누르면 된다)
    for (let i = 0; i < 5; i++) {
      await hearts.first().click()
    }

    // 화면: 채워진 하트가 5개 늘어난다
    await expect(page.getByRole('button', { name: '찜 취소' })).toHaveCount(
      before.length + 5,
    )

    // 서버: 5곳이 더 저장된다
    await expect
      .poll(async () => (await (await request.get(`${API}/api/favorites`)).json()).length)
      .toBe(before.length + 5)

    // 새로 불러온 찜 목록 화면에도 보인다
    await page.goto('/favorites')
    await expect(page.getByRole('button', { name: '찜 취소' })).toHaveCount(
      before.length + 5,
    )
  } finally {
    // 테스트가 새로 만든 찜만 지운다
    const after = await (await request.get(`${API}/api/favorites`)).json()
    for (const p of after) {
      if (!beforeIds.includes(p.contentid)) {
        await request.delete(`${API}/api/favorites/${encodeURIComponent(p.contentid)}`)
      }
    }
  }
})
