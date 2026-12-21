import { Link } from "react-router-dom";
export function Mark() {
  return (
    <svg
      width="36"
      height="36"
      viewBox="0 0 36 36"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M2 12Q2 3 11 3H25Q34 3 34 12V21Q34 30 25 30H15L7 35V29Q2 27 2 21Z"
        fill="currentColor"
      />
      <path
        stroke="white"
        strokeWidth="3"
        strokeLinecap="round"
        d="M10 16v2m5-7v12m6-10v8m5-6v3"
      />
    </svg>
  );
}
export default function Brand() {
  return (
    <Link className="brand" to="/">
      <Mark />
      RAGBot
    </Link>
  );
}
