<template>
  <svg class="logo-mark" viewBox="0 0 48 48" role="img" aria-label="Şəxsi Köməkçi loqosu">
    <defs>
      <linearGradient id="brandGrad" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#ff7ac6" />
        <stop offset="0.52" stop-color="#a878ff" />
        <stop offset="1" stop-color="#5fe3ff" />
      </linearGradient>
      <linearGradient id="brandShine" x1="0" y1="0" x2="1" y2="1">
        <stop offset="0" stop-color="#ffffff" stop-opacity="0.55" />
        <stop offset="0.5" stop-color="#ffffff" stop-opacity="0" />
      </linearGradient>
    </defs>
    <rect width="48" height="48" rx="15" fill="url(#brandGrad)" />
    <rect
      x="0.7"
      y="0.7"
      width="46.6"
      height="46.6"
      rx="14.3"
      fill="none"
      stroke="url(#brandShine)"
      stroke-width="1.4"
    />
    <g class="logo-orbit" fill="none" stroke="rgba(255,255,255,0.55)" stroke-width="1.3">
      <circle cx="24" cy="24" r="14.2" stroke-dasharray="3 6.5" />
    </g>
    <path
      class="logo-star"
      d="M24 8.2C25 16.6 30.4 22 38.8 23C30.4 24 25 29.4 24 37.8C23 29.4 17.6 24 9.2 23C17.6 22 23 16.6 24 8.2Z"
      fill="#ffffff"
    />
    <circle cx="35.4" cy="12.8" r="2.6" fill="#9ff0ff" />
  </svg>
</template>
