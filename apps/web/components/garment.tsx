import { DRAWINGS, garmentKey, garmentTone, hangs } from "../lib/garments.ts";

/** The greys every drawing is filled with. Once per page, before the drawings (see Shell). */
export function GarmentGreys() {
  return (
    <svg className="garment-greys" width="0" height="0" aria-hidden="true" focusable="false">
      <defs>
        {(["light", "mid", "dark"] as const).map((tone) => (
          <linearGradient key={tone} id={`garment-${tone}`} x1="0" y1="0" x2="1" y2="1">
            <stop className={`grey-${tone}-from`} offset="0" />
            <stop className={`grey-${tone}-to`} offset="1" />
          </linearGradient>
        ))}
      </defs>
    </svg>
  );
}

/** A drawn piece of clothing, for an item without a photo. Decoration: the item's name says it. */
export function Garment({ type, colour }: { type?: string | null; colour?: string | null }) {
  const tone = garmentTone(colour);
  const { shape, folds } = DRAWINGS[garmentKey(type)];
  return (
    <svg className="garment" data-tone={tone} viewBox="0 0 120 146" aria-hidden="true" focusable="false">
      <path className="garment-shape" d={shape} fill={`url(#garment-${tone})`} fillRule="evenodd" />
      <path className="garment-folds" d={folds} />
    </svg>
  );
}

export type RailPiece = { type?: string | null; colour?: string | null };
const SAMPLE: RailPiece[] = [
  { type: "jalabiya", colour: "white" }, { type: "trousers", colour: "black" },
  { type: "toob", colour: "grey" }, { type: "shirt", colour: "white" },
];

/** A clothes rail with the first four pieces that hang, and empty hangers in the places left. While the pieces
    are loading it keeps its full height, so the page does not jump. */
export function Rail({ pieces = SAMPLE, loading = false }: { pieces?: RailPiece[]; loading?: boolean }) {
  const hung = pieces.filter((p) => hangs(p.type)).slice(0, 4);
  const shown: Array<RailPiece | null> = [...hung, ...Array<null>(4 - hung.length).fill(null)];
  return (
    <div className="rail" data-empty={(!loading && hung.length === 0) || undefined} aria-hidden="true">
      {shown.map((piece, n) => (
        <span key={n} className="rail-piece">
          <svg className="rail-hook" viewBox="0 0 40 26" focusable="false">
            <path d={`M20 14V9Q26 8 24 4Q20 0 17 5M20 14L4 25M20 14L36 25${piece ? "" : "M4 25H36"}`} />
          </svg>
          {piece ? <Garment type={piece.type} colour={piece.colour} /> : null}
        </span>
      ))}
    </div>
  );
}
