export function BrandMark({ size = 36 }: { size?: number }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 128 128"
      fill="none"
      className="brand-mark-svg"
      aria-hidden="true"
    >
      <defs>
        <linearGradient id="hs-logo-cool" x1="16" y1="16" x2="68" y2="112" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="var(--brand-bright, #1E8C8E)" />
          <stop offset="100%" stopColor="var(--brand, #0E565B)" />
        </linearGradient>
        <linearGradient id="hs-logo-warm" x1="60" y1="16" x2="112" y2="112" gradientUnits="userSpaceOnUse">
          <stop offset="0%" stopColor="var(--accent, #EE8B47)" />
          <stop offset="100%" stopColor="var(--heat, #C24322)" />
        </linearGradient>
      </defs>
      <path
        d="M64 8L18 25v31c0 31.5 19.6 54.4 46 64 26.4-9.6 46-32.5 46-64V25L64 8z"
        fill="var(--surface, #FFFFFF)"
      />
      <path
        d="M59 17C35 29 28 49 36 69c5 12 12 22 17 37"
        stroke="url(#hs-logo-cool)"
        strokeWidth="6.2"
        strokeLinecap="round"
      />
      <path
        d="M56 32C41 42 38 58 45 73c3 7 8 15 11 25"
        stroke="url(#hs-logo-cool)"
        strokeWidth="5.4"
        strokeLinecap="round"
        opacity="0.88"
      />
      <path
        d="M69 17c24 12 31 32 23 52-5 12-12 22-17 37"
        stroke="url(#hs-logo-warm)"
        strokeWidth="6.2"
        strokeLinecap="round"
      />
      <path
        d="M72 32c15 10 18 26 11 41-3 7-8 15-11 25"
        stroke="url(#hs-logo-warm)"
        strokeWidth="5.4"
        strokeLinecap="round"
        opacity="0.88"
      />
      <path
        d="M64 8L18 25v31c0 31.5 19.6 54.4 46 64"
        stroke="url(#hs-logo-cool)"
        strokeWidth="4.8"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <path
        d="M64 8l46 17v31c0 31.5-19.6 54.4-46 64"
        stroke="url(#hs-logo-warm)"
        strokeWidth="4.8"
        strokeLinejoin="round"
        strokeLinecap="round"
      />
      <rect
        x="56.5"
        y="52.5"
        width="15"
        height="15"
        rx="3"
        transform="rotate(45 64 60)"
        fill="var(--brand, #136B6E)"
        stroke="var(--surface, #FFFFFF)"
        strokeWidth="3.5"
      />
    </svg>
  );
}
