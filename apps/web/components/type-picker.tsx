"use client";

import { ITEM_TYPES, typeName } from "../lib/item-types.ts";
import { useApp } from "./app-context.tsx";

/** The item types as buttons under the type field: one press fills it (phase 2, W2). */
export function TypePicker({ value, onPick }: { value: string; onPick: (name: string) => void }) {
  const { locale, t } = useApp();
  return (
    <div className="filter-group type-picker" role="group" aria-label={t.item.typeQuickPick}>
      {ITEM_TYPES.map((type) => {
        const name = typeName(type, locale);
        return (
          <button key={type.key} type="button" className="filter-btn" aria-pressed={value.trim() === name}
            onClick={() => onPick(name)}>
            {name}
          </button>
        );
      })}
    </div>
  );
}
