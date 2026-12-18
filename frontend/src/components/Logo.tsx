export function Logo({ className = "h-8 w-8" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 40 40"
      fill="none"
      xmlns="http://www.w3.org/2000/svg"
      className={className}
      aria-hidden="true"
    >
      <path
        d="M20 3L6 9V19C6 28.1 11.98 36.4 20 38.5C28.02 36.4 34 28.1 34 19V9L20 3Z"
        fill="#102338"
        stroke="#72C7F4"
        strokeWidth="2.2"
      />
      <path
        d="M11 21H29M13 26H27"
        stroke="#72C7F4"
        strokeWidth="2"
        strokeLinecap="round"
        strokeDasharray="3 3"
      />
      <path
        d="M13 16L17.5 12L22.5 16L27 12"
        stroke="#F2F7FB"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
      <circle cx="27" cy="12" r="2.2" fill="#22C55E" />
    </svg>
  );
}
