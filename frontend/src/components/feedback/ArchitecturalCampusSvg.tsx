/** Calm architectural isometric SVG fallback used for WebGL failure / weak devices / auth split visual. */
export function ArchitecturalCampusSvg({ className = "w-full h-full" }: { className?: string }) {
  return (
    <svg
      viewBox="0 0 800 560"
      className={className}
      role="img"
      aria-label="Architectural illustration of Green Meadows Residency blocks, gardens, and pathways"
      xmlns="http://www.w3.org/2000/svg"
    >
      <defs>
        <linearGradient id="sky" x1="0" y1="0" x2="0" y2="1">
          <stop offset="0%" stopColor="#E6EEEC" />
          <stop offset="100%" stopColor="#F7F7F2" />
        </linearGradient>
      </defs>
      <rect width="800" height="560" fill="url(#sky)" />

      {/* Ground plinth & lawns */}
      <polygon points="400,190 735,345 400,505 65,345" fill="#E8EAE5" />
      <polygon points="400,206 705,345 400,486 95,345" fill="#A9BDAA" opacity="0.62" />

      {/* Internal courtyard pathway */}
      <polygon points="400,275 565,350 400,425 235,350" fill="#F7F7F2" opacity="0.92" />
      <polygon points="400,295 520,350 400,405 280,350" fill="#A9BDAA" opacity="0.45" />

      {/* Block A (Left) */}
      <g>
        <polygon points="150,185 245,140 320,175 225,220" fill="#E8EAE5" />
        <polygon points="150,185 225,220 225,350 150,315" fill="#F7F7F2" stroke="#D3D8D1" />
        <polygon points="225,220 320,175 320,305 225,350" fill="#DFE3DC" stroke="#CFD5CC" />
        <polygon points="150,185 245,140 320,175 225,220" fill="none" stroke="#183B38" strokeWidth="2.5" />
        {/* Windows */}
        {[215, 248, 281, 314].map((y, i) => (
          <g key={i} fill="#183B38" opacity="0.72">
            <rect x="166" y={y - 16} width="18" height="14" rx="1" transform={`skewY(25) translate(0, ${-74})`} />
            <rect x="196" y={y - 16} width="18" height="14" rx="1" transform={`skewY(25) translate(0, ${-88})`} />
            <rect x="242" y={y - 16} width="22" height="14" rx="1" transform={`skewY(-25) translate(0, ${114})`} />
            <rect x="278" y={y - 16} width="22" height="14" rx="1" transform={`skewY(-25) translate(0, ${131})`} />
          </g>
        ))}
      </g>

      {/* Block B (Center Hero) */}
      <g>
        <polygon points="315,155 415,108 505,150 405,198" fill="#183B38" opacity="0.92" />
        <polygon points="315,155 405,198 405,348 315,305" fill="#F7F7F2" stroke="#CFD5CC" />
        <polygon points="405,198 505,150 505,300 405,348" fill="#DDE2DA" stroke="#C8CFC5" />
        {[200, 236, 272, 308].map((y, i) => (
          <g key={i} fill="#183B38" opacity="0.78">
            <polygon points={`332,${y - 26} 354,${y - 16} 354,${y} 332,${y - 10}`} />
            <polygon points={`366,${y - 10} 388,${y} 388,${y + 16} 366,${y + 6}`} />
            <polygon points={`422,${y - 4} 448,${y - 16} 448,${y} 422,${y + 12}`} />
            <polygon points={`462,${y - 23} 488,${y - 35} 488,${y - 19} 462,${y - 7}`} />
          </g>
        ))}
      </g>

      {/* Block C (Right) */}
      <g>
        <polygon points="495,195 585,152 655,186 565,229" fill="#E8EAE5" stroke="#183B38" strokeWidth="2.5" />
        <polygon points="495,195 565,229 565,355 495,321" fill="#F7F7F2" stroke="#D3D8D1" />
        <polygon points="565,229 655,186 655,312 565,355" fill="#DFE3DC" stroke="#CFD5CC" />
        {[240, 272, 304].map((y, i) => (
          <g key={i} fill="#183B38" opacity="0.68">
            <polygon points={`510,${y - 22} 532,${y - 12} 532,${y + 2} 510,${y - 8}`} />
            <polygon points={`582,${y - 8} 606,${y - 19} 606,${y - 5} 582,${y + 6}`} />
            <polygon points={`618,${y - 25} 640,${y - 35} 640,${y - 21} 618,${y - 11}`} />
          </g>
        ))}
      </g>

      {/* Stylized low-poly trees */}
      {[
        [135, 340, 18],
        [240, 388, 16],
        [340, 420, 19],
        [465, 425, 17],
        [595, 378, 18],
        [665, 336, 15],
        [398, 344, 15],
      ].map(([cx, cy, r], i) => (
        <g key={i}>
          <rect x={cx - 2} y={cy} width="4" height="16" fill="#6F5D4F" />
          <polygon points={`${cx},${cy - r * 1.4} ${cx + r},${cy + 2} ${cx - r},${cy + 2}`} fill="#183B38" opacity={i % 2 === 0 ? 0.85 : 0.7} />
          <polygon points={`${cx},${cy - r * 1.4} ${cx + r * 0.4},${cy + 2} ${cx - r},${cy + 2}`} fill="#A9BDAA" opacity="0.6" />
        </g>
      ))}
    </svg>
  );
}
