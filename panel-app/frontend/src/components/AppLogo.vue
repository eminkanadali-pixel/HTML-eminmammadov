<template>
  <svg class="logo-mark" viewBox="0 0 48 48" role="img" aria-label="Şəxsi Köməkçi loqosu">
    <defs>
      <linearGradient id="brandGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="var(--violet)" />
        <stop offset="0.5" stop-color="var(--ac)" />
        <stop offset="1" stop-color="var(--ac2)" />
      </linearGradient>
      <radialGradient id="brandGlow" cx="0.28" cy="0.18" r="0.85">
        <stop offset="0" stop-color="#ffffff" stop-opacity="0.42" />
        <stop offset="0.55" stop-color="#ffffff" stop-opacity="0" />
      </radialGradient>
      <linearGradient id="needleLight" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#ffffff" />
        <stop offset="1" stop-color="#efe6ff" />
      </linearGradient>
    </defs>
    <rect width="48" height="48" rx="15" fill="url(#brandGrad)" />
    <rect width="48" height="48" rx="15" fill="url(#brandGlow)" />
    <rect
      x="0.9"
      y="0.9"
      width="46.2"
      height="46.2"
      rx="14.2"
      fill="none"
      stroke="rgba(255,255,255,0.26)"
      stroke-width="1.2"
    />
    <circle
      cx="24"
      cy="24"
      r="13.6"
      fill="none"
      stroke="rgba(255,255,255,0.5)"
      stroke-width="1.2"
    />
    <g transform="rotate(38 24 24)">
      <path d="M24 8.5 27.6 24H20.4Z" fill="url(#needleLight)" />
      <path d="M24 39.5 20.4 24h7.2Z" fill="rgba(255,255,255,0.42)" />
    </g>
    <circle cx="24" cy="24" r="2.5" fill="var(--ac-ink)" />
    <circle cx="24" cy="24" r="1.1" fill="#ffffff" />
  </svg>
</template>
