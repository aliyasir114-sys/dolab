const PATHS = {
  wardrobe: "M4 3h16v17H4zM12 3v17M9.5 11v2M14.5 11v2M6 20v2M18 20v2",
  stylist: "M12 9.5V8q3-1 2-3.5-2-2-4 0M12 9.5L2 18h20z",
  market: "M4 9h16v12H4zM3 9l2-6h14l2 6M8 9v2.5M16 9v2.5M10 21v-6h4v6",
  heritage: "M12 3l9 9-9 9-9-9zM12 8l4 4-4 4-4-4z",
  dashboard: "M4 21V12M10 21V4M16 21V9M22 21H2",
  profile: "M12 12a4.5 4.5 0 1 0 0-9 4.5 4.5 0 0 0 0 9ZM3 22q0-7 9-7t9 7",
};

/** The icon of a section in the phone's bottom bar; its label is always written beside it. */
export function NavIcon({ page }: { page: keyof typeof PATHS }) {
  return (
    <svg className="nav-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path d={PATHS[page]} />
    </svg>
  );
}
