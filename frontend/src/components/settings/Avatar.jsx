/** Round silhouette avatar: short hair for a male voice, bob hair for a female voice. */
export default function Avatar({ gender, on }) {
  const bg = on ? '#CFE7E0' : '#F1F1F1', fg = on ? '#0B5D4F' : '#8E9194'
  const id = `av-${gender}`
  return (
    <svg viewBox="0 0 100 100" className="w-full h-full" aria-hidden="true" focusable="false">
      <defs><clipPath id={id}><circle cx="50" cy="50" r="50" /></clipPath></defs>
      <circle cx="50" cy="50" r="50" fill={bg} />
      <g clipPath={`url(#${id})`} fill={fg}>
        {gender === 'female' ? (
          <>
            {/* bob hair, then neck and shoulders */}
            <path d="M27 40 C27 22 38 15 50 15 C62 15 73 22 73 40 C73 48 75 55 77 60 C77 64 74 65 70 65 L30 65 C26 65 23 64 23 60 C25 55 27 48 27 40Z" />
            <path d="M42 62 H58 V76 C58 79 64 81 72 83 C82 86 90 91 94 100 H6 C10 91 18 86 28 83 C36 81 42 79 42 76Z" />
          </>
        ) : (
          <>
            {/* short hair with a quiff, ears, neck and shoulders */}
            <path d="M32 40 C30 24 38 16 50 16 C56 12 62 14 66 18 C70 22 70 30 68 40 C68 52 60 61 50 61 C40 61 32 52 32 40Z" />
            <ellipse cx="30.5" cy="44" rx="3.2" ry="5" /><ellipse cx="69.5" cy="44" rx="3.2" ry="5" />
            <path d="M40 58 H60 V74 C60 78 66 80 74 82 C84 85 91 91 95 100 H5 C9 91 16 85 26 82 C34 80 40 78 40 74Z" />
          </>
        )}
      </g>
    </svg>
  )
}
