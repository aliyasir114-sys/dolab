"use client";

import { useEffect, useId, useRef, useState, type ReactNode, type RefObject } from "react";
import { createPortal } from "react-dom";

const FOCUSABLE = 'button:not([disabled]), [href], input:not([disabled]), select:not([disabled]), textarea:not([disabled]), [tabindex]:not([tabindex="-1"])';

/**
 * A dialog in the design system's pattern (theme.css section 12, showcase.html): while it is open
 * the page behind is inert and does not scroll; Tab stays inside; Escape and the close button
 * close it; on close, focus and the scroll position go back to where they were. Focus starts on
 * `focusRef` if given, else on the first control inside.
 */
export function Modal({
  open, title, closeLabel, onClose, children, footer, focusRef, className,
}: {
  open: boolean;
  title: string;
  closeLabel: string;
  onClose: () => void;
  children: ReactNode;
  footer?: ReactNode;
  focusRef?: RefObject<HTMLElement | null>;
  className?: string;
}) {
  const id = useId();
  const box = useRef<HTMLDivElement>(null);
  // Mounted hidden first, then shown, so the theme's fade runs.
  const [shown, setShown] = useState(false);

  // The latest handler, without re-running the effect below on every render.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;

  useEffect(() => {
    if (!open) return;
    const previous = document.activeElement as HTMLElement | null;
    const scrollY = window.scrollY;
    const html = document.documentElement;
    const page = document.querySelector<HTMLElement>(".shell");
    html.classList.toggle("has-classic-scrollbar", window.innerWidth > html.clientWidth);
    html.classList.add("is-scroll-locked");
    if (page) page.inert = true;
    const frame = requestAnimationFrame(() => setShown(true));

    function onKey(event: KeyboardEvent) {
      const dialog = box.current;
      if (!dialog) return;
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab") return;
      const items = Array.from(dialog.querySelectorAll<HTMLElement>(FOCUSABLE));
      if (!items.length) return;
      const first = items[0];
      const last = items[items.length - 1];
      if (!dialog.contains(document.activeElement)) {
        event.preventDefault();
        (event.shiftKey ? last : first).focus();
      } else if (event.shiftKey && document.activeElement === first) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && document.activeElement === last) {
        event.preventDefault();
        first.focus();
      }
    }
    function keepFocus(event: FocusEvent) {
      const dialog = box.current;
      if (dialog && !dialog.contains(event.target as Node)) dialog.querySelector<HTMLElement>(FOCUSABLE)?.focus();
    }
    document.addEventListener("keydown", onKey);
    document.addEventListener("focusin", keepFocus);
    return () => {
      cancelAnimationFrame(frame);
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("focusin", keepFocus);
      // The page must be interactive again before focus can return to it.
      if (page) page.inert = false;
      html.classList.remove("is-scroll-locked", "has-classic-scrollbar");
      window.scrollTo(0, scrollY);
      if (previous?.isConnected) previous.focus({ preventScroll: true });
      setShown(false);
    };
  }, [open]);

  // Focus moves in once the dialog is visible: an element under visibility:hidden cannot take it.
  useEffect(() => {
    if (!shown) return;
    const target = focusRef?.current ?? box.current?.querySelector<HTMLElement>(`.modal-body ${FOCUSABLE.split(", ").join(", .modal-body ")}`)
      ?? box.current?.querySelector<HTMLElement>(FOCUSABLE);
    target?.focus({ preventScroll: true });
  }, [shown, focusRef]);

  if (!open || typeof document === "undefined") return null;
  return createPortal(
    <div className="modal-overlay" aria-hidden={shown ? "false" : "true"}>
      <div ref={box} className={className ? `modal-content ${className}` : "modal-content"} role="dialog" aria-modal="true"
        aria-labelledby={`${id}-title`} aria-describedby={`${id}-body`}>
        <div className="modal-header">
          <h2 id={`${id}-title`} className="modal-title">{title}</h2>
          <button type="button" className="modal-close" aria-label={closeLabel} onClick={onClose}>
            <svg aria-hidden="true" width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2">
              <line x1="18" y1="6" x2="6" y2="18" />
              <line x1="6" y1="6" x2="18" y2="18" />
            </svg>
          </button>
        </div>
        <div id={`${id}-body`} className="modal-body">{children}</div>
        {footer ? <div className="modal-footer">{footer}</div> : null}
      </div>
    </div>,
    document.body,
  );
}

/**
 * A confirmation dialog. Focus starts on Cancel, so a stray Enter never confirms a deletion.
 */
export function ConfirmDialog({
  open, title, body, confirmLabel, cancelLabel, closeLabel, busy = false, error, onConfirm, onCancel,
}: {
  open: boolean;
  title: string;
  body: ReactNode;
  confirmLabel: string;
  cancelLabel: string;
  closeLabel: string;
  busy?: boolean;
  /** A failure shown inside the dialog (role="alert", empty until there is one). */
  error?: string;
  onConfirm: () => void;
  onCancel: () => void;
}) {
  const cancel = useRef<HTMLButtonElement>(null);
  return (
    <Modal open={open} title={title} closeLabel={closeLabel} onClose={onCancel} focusRef={cancel}
      footer={
        <>
          <button ref={cancel} type="button" className="btn btn-secondary" onClick={onCancel}>{cancelLabel}</button>
          <button type="button" className="btn btn-primary" aria-busy={busy}
            onClick={() => { if (!busy) onConfirm(); }}>{confirmLabel}</button>
        </>
      }>
      {body}
      <div className="form-error dialog-error" role="alert">{error ? <span>{error}</span> : null}</div>
    </Modal>
  );
}
