<template>
  <svg class="logo-mark" viewBox="0 0 48 48" role="img" aria-label="Şəxsi Köməkçi loqosu">
    <defs>
      <linearGradient id="brandGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#8b5cf6" />
        <stop offset="0.52" stop-color="#6366f1" />
        <stop offset="1" stop-color="#22d3ee" />
      </linearGradient>
      <linearGradient id="brandShine" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#ffffff" stop-opacity="0.55" />
        <stop offset="0.55" stop-color="#ffffff" stop-opacity="0" />
      </linearGradient>
    </defs>
    <rect width="48" height="48" rx="15" fill="url(#brandGrad)" />
    <rect
      x="0.8"
      y="0.8"
      width="46.4"
      height="46.4"
      rx="14.2"
      fill="none"
      stroke="url(#brandShine)"
      stroke-width="1.4"
    />
    <rect x="13.2" y="12" width="5.8" height="24" rx="2.4" fill="#ffffff" />
    <path d="M19.2 23.2 28.8 12h7.4L24.4 24l11.8 12h-7.4L19.2 25.4Z" fill="#ffffff" />
    <circle cx="37.2" cy="11.2" r="2.5" fill="#ffd166" />
  </svg>
</template>
