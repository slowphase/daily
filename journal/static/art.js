const paths = ['M4 20l4-1L21 6l-3-3L5 16z M15 6l3 3', 'M4 19V11M10 19V5M16 19v-6M22 19V8',
  'M3 4h18v5H3z M5 9v11h14V9 M10 13h4', 'M14 6l-6 6 6 6', 'M10 6l6 6-6 6',
  'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M8 14q4 5 8 0M9 9v.5M15 9v.5', 'M14 2L4 14h7l-1 8 10-12h-7z',
  'M2 9q5-4 10 0t10 0M2 15q5-4 10 0t10 0', 'M4 12l5 5L20 6'
]
const icon = i =>
  '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round"><path d="' +
  paths[i] + '"/></svg>'
const art =
  `<svg aria-hidden="true" class="art" viewBox="0 0 440 160" preserveAspectRatio="xMaxYMax meet"><defs><linearGradient id="fade"><stop stop-color="#14151b"/><stop offset="1" stop-color="#14151b" stop-opacity="0"/></linearGradient><pattern id="grain" width="4" height="4" patternUnits="userSpaceOnUse"><path d="M0 0h4" stroke="#14151b" stroke-opacity=".25"/></pattern></defs><circle cx="306" cy="87" r="38" fill="#e2e1dd"/><circle cx="306" cy="87" r="38" fill="url(#grain)"/><path fill="#696c76" d="M0 141L95 115 130 102 142 100 168 86 192 94 216 105 231 104 270 116 290 111 311 114 348 98 366 93 392 77 406 80 440 64V160H0Z"/><path fill="#4d515c" d="M0 121L57 94 87 98 119 111 155 112 203 128 242 118 293 132 326 117 356 116 403 89 440 86V160H0Z"/><path fill="#353943" d="M0 132L132 113 153 119 181 119 216 129 260 137 291 138 333 129 377 104 408 108 440 94V160H0Z"/><path fill="#232630" d="M0 151Q69 132 120 133T225 145T363 129L399 124 440 109V160H0Z"/><path d="M187 55q6-1 9 4 3-6 10-6M218 43q4 0 6 3 3-4 7-4M223 66q4 0 6 3 2-4 6-4" stroke="#bbbdc5" fill="none" stroke-width="1.5"/><rect width="235" height="160" fill="url(#fade)"/></svg>`
const names = ['Mood', 'Energy', 'Calmness'],
  col = names.map(() => 'var(--accent)'),
  ramp = ['#292b36', '#C96868', '#D98450', '#E5D878', '#52A568', '#82BCF0'],
  words = [
    ['Awful', 'Low', 'Okay', 'Good', 'Great'],
    ['Drained', 'Low', 'Moderate', 'Energetic', 'Full of energy'],
    ['Very tense', 'On edge', 'Neutral', 'Relaxed', 'At ease']
  ]
