"use client";

import { useEffect, useRef, useState, type PointerEvent as ReactPointerEvent } from "react";
import { useApp } from "./app-context.tsx";

/*
 * Touch gestures for the phone (notice #204). Each one is a shortcut: what it does can always be
 * done with a button too, so a mouse, a keyboard or a screen reader loses nothing.
 */

import { LONG_PRESS_MS, PRESS_SLOP, PULL_TRIGGER, pullDistance, swipeStep } from "../lib/gestures.ts";

export { LONG_PRESS_MS, PULL_TRIGGER, SWIPE_MIN, pullDistance, swipeStep } from "../lib/gestures.ts";

/**
 * Swipe left or right on an element (touch and pen only; a mouse drags text as usual). Returns a
 * ref to put on the element, so it works even when the element appears after the first render.
 */
export function useSwipe(onStep: (step: "next" | "previous") => void): (el: HTMLElement | null) => void {
  const { locale } = useApp();
  const handler = useRef(onStep);
  handler.current = onStep;
  const [el, setEl] = useState<HTMLElement | null>(null);
  useEffect(() => {
    if (!el) return;
    let start: { x: number; y: number; id: number } | null = null;
    const down = (e: PointerEvent) => {
      if (e.pointerType === "mouse" || !e.isPrimary) return;
      start = { x: e.clientX, y: e.clientY, id: e.pointerId };
    };
    const up = (e: PointerEvent) => {
      if (!start || e.pointerId !== start.id) return;
      const step = swipeStep(e.clientX - start.x, e.clientY - start.y, locale === "ar");
      start = null;
      if (step) handler.current(step);
    };
    const cancel = () => { start = null; };
    el.addEventListener("pointerdown", down);
    el.addEventListener("pointerup", up);
    el.addEventListener("pointercancel", cancel);
    return () => {
      el.removeEventListener("pointerdown", down);
      el.removeEventListener("pointerup", up);
      el.removeEventListener("pointercancel", cancel);
    };
  }, [el, locale]);
  return setEl;
}

/**
 * Pull down at the top of the page to load it again. Shows how far it has been pulled, then a
 * spinner while it loads. The browser's own pull-to-reload is turned off while this is on the
 * page, so the two never run together.
 */
export function PullToRefresh({ onRefresh }: { onRefresh: () => Promise<unknown> }) {
  const { t } = useApp();
  const [pull, setPull] = useState(0);
  const [busy, setBusy] = useState(false);
  const refresh = useRef(onRefresh);
  refresh.current = onRefresh;
  const state = useRef({ startY: null as number | null, distance: 0, busy: false });

  useEffect(() => {
    const html = document.documentElement;
    html.classList.add("has-pull-refresh");
    const s = state.current;
    const begin = (e: TouchEvent) => {
      // Only from the very top, with one finger, and not inside a dialog.
      if (s.busy || e.touches.length !== 1 || window.scrollY > 0 || html.classList.contains("is-scroll-locked")) {
        s.startY = null;
        return;
      }
      s.startY = e.touches[0].clientY;
    };
    const move = (e: TouchEvent) => {
      if (s.startY === null) return;
      const dy = e.touches[0].clientY - s.startY;
      if (dy <= 0 || window.scrollY > 0) {
        s.distance = 0;
        setPull(0);
        return;
      }
      s.distance = pullDistance(dy);
      setPull(s.distance);
    };
    const end = () => {
      if (s.startY === null) return;
      s.startY = null;
      const go = s.distance >= PULL_TRIGGER * 0.5;
      s.distance = 0;
      setPull(0);
      if (!go) return;
      s.busy = true;
      setBusy(true);
      Promise.resolve(refresh.current()).catch(() => undefined).finally(() => {
        s.busy = false;
        setBusy(false);
      });
    };
    window.addEventListener("touchstart", begin, { passive: true });
    window.addEventListener("touchmove", move, { passive: true });
    window.addEventListener("touchend", end);
    window.addEventListener("touchcancel", end);
    return () => {
      html.classList.remove("has-pull-refresh");
      window.removeEventListener("touchstart", begin);
      window.removeEventListener("touchmove", move);
      window.removeEventListener("touchend", end);
      window.removeEventListener("touchcancel", end);
    };
  }, []);

  const ready = pull >= PULL_TRIGGER * 0.5;
  const label = busy ? t.gestures.refreshing : pull > 0 ? (ready ? t.gestures.release : t.gestures.pull) : "";
  return (
    <div className="pull-refresh" data-active={pull > 0 || busy || undefined} data-ready={ready || undefined}
      data-busy={busy || undefined} style={{ ["--pull" as string]: `${busy ? PULL_TRIGGER * 0.5 : pull}px` }}>
      <span className="pull-refresh-mark" aria-hidden="true" />
      <span className="pull-refresh-text" role="status">{label}</span>
    </div>
  );
}

/**
 * A long press (touch or pen) calls onLongPress instead of following the link or button it was
 * on. A short tap still works as usual, and moving the finger cancels the press.
 */
export function useLongPress(onLongPress: () => void) {
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);
  const start = useRef<{ x: number; y: number } | null>(null);
  const fired = useRef(false);
  const stop = () => {
    if (timer.current) clearTimeout(timer.current);
    timer.current = null;
    start.current = null;
  };
  useEffect(() => stop, []);
  return {
    onPointerDown(e: ReactPointerEvent) {
      fired.current = false;
      if (e.pointerType === "mouse" || !e.isPrimary) return;
      start.current = { x: e.clientX, y: e.clientY };
      timer.current = setTimeout(() => {
        fired.current = true;
        timer.current = null;
        navigator.vibrate?.(10);
        onLongPress();
      }, LONG_PRESS_MS);
    },
    onPointerMove(e: ReactPointerEvent) {
      const from = start.current;
      if (from && Math.hypot(e.clientX - from.x, e.clientY - from.y) > PRESS_SLOP) stop();
    },
    onPointerUp: stop,
    onPointerCancel: stop,
    // The press opened the actions: the click that ends it must not open the item as well.
    onClickCapture(e: { preventDefault(): void; stopPropagation(): void }) {
      if (!fired.current) return;
      fired.current = false;
      e.preventDefault();
      e.stopPropagation();
    },
    // Phones show their own menu on a long press of a link; this one replaces it.
    onContextMenu(e: { preventDefault(): void; nativeEvent: Event }) {
      const native = e.nativeEvent as PointerEvent;
      if (native.pointerType && native.pointerType !== "mouse") e.preventDefault();
    },
  };
}
