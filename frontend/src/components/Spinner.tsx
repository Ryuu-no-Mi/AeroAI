interface SpinnerProps {
  label?: string;
}

export function Spinner({ label = "Cargando" }: SpinnerProps) {
  return (
    <span role="status" className="inline-flex items-center">
      <svg
        className="h-4 w-4 animate-spin text-sky-400"
        viewBox="0 0 24 24"
        fill="none"
        aria-hidden="true"
      >
        <circle
          className="opacity-25"
          cx="12"
          cy="12"
          r="10"
          stroke="currentColor"
          strokeWidth="4"
        />
        <path
          className="opacity-75"
          fill="currentColor"
          d="M4 12a8 8 0 0 1 8-8v4a4 4 0 0 0-4 4H4z"
        />
      </svg>
      <span className="sr-only">{label}</span>
    </span>
  );
}