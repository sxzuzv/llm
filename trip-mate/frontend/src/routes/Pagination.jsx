const BLOCK = 5; // 한 블럭에 보이는 쪽 수

// 블럭은 고정이다: 1~5, 6~10, 11~15 ...
// 아이콘 4개(눈에 보이는 글자는 숫자뿐):
//   « 이전 블럭의 마지막 쪽   ‹ 한 쪽 앞   › 한 쪽 뒤   » 다음 블럭의 첫 쪽
// 갈 곳이 없는 아이콘은 흐리게 보이고 눌러도 동작하지 않는다.
export default function Pagination({ page, totalPages, onPage }) {
  if (totalPages <= 1) return null;

  const start = Math.floor((page - 1) / BLOCK) * BLOCK + 1;
  const end = Math.min(start + BLOCK - 1, totalPages);
  const numbers = [];
  for (let n = start; n <= end; n++) numbers.push(n);

  const buttons = [
    { icon: "bi-chevron-double-left", label: "이전 블럭", to: start - 1, disabled: start === 1 },
    { icon: "bi-chevron-left", label: "이전 쪽", to: page - 1, disabled: page === 1 },
  ];
  const after = [
    { icon: "bi-chevron-right", label: "다음 쪽", to: page + 1, disabled: page === totalPages },
    { icon: "bi-chevron-double-right", label: "다음 블럭", to: end + 1, disabled: end === totalPages },
  ];

  function iconItem({ icon, label, to, disabled }) {
    return (
      <li key={icon} className={`page-item ${disabled ? "disabled" : ""}`}>
        <button
          type="button"
          className="page-link"
          aria-label={label}
          disabled={disabled}
          onClick={() => onPage(to)}
        >
          <i className={`bi ${icon}`}></i>
        </button>
      </li>
    );
  }

  return (
    <nav className="mt-4" aria-label="쪽 이동">
      <ul className="pagination justify-content-center">
        {buttons.map(iconItem)}
        {numbers.map((n) => (
          <li key={n} className={`page-item ${n === page ? "active" : ""}`}>
            <button
              type="button"
              className="page-link"
              aria-current={n === page ? "page" : undefined}
              onClick={() => onPage(n)}
            >
              {n}
            </button>
          </li>
        ))}
        {after.map(iconItem)}
      </ul>
    </nav>
  );
}
