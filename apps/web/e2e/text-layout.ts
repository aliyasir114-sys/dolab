/**
 * Measures how the page's text is laid out, inside the browser (passed to page.evaluate, so it
 * uses nothing from outside its own body). Used by e2e/typography.test.ts.
 *
 * A "block" is the nearest non-inline element around a piece of text. For each visible block:
 * - its lines are found from the position of every character (Range rects), so the count is what
 *   the reader sees with the fonts actually loaded;
 * - controls (buttons, header links, chips, filters, status pills) must stay on one line;
 * - running text must not pass `maxChars` characters on any line (WCAG 1.4.8 suggests 80);
 * - no line may stick out of its block, and no block may be cut by an overflow it cannot show;
 * - nothing may reach past the screen's edges, and the page must not scroll sideways. Text in a row
 *   made to be swiped (data-scroll-row, and it really scrolls) may wait past the edge; it is still
 *   measured against its own box and must stay on one line where that is asked.
 */
export type TextFinding = {
  kind: "sideways" | "outside" | "overflow" | "clipped" | "wrapped" | "long" | "system-font";
  where: string;
  detail: string;
  /** For "clipped" text in a field: cut at the side ("x") or above/below ("y"). */
  axis?: "x" | "y";
};

export function measureText(maxChars: number): TextFinding[] {
  const CONTROLS = "button, .btn, .app-nav a, .chip span, .filter-btn, .status-pill, .back-link, .form-links a";
  const findings: TextFinding[] = [];
  const vw = document.documentElement.clientWidth;
  const where = (el: Element) => {
    const cls = typeof el.className === "string" && el.className.trim() ? `.${el.className.trim().split(/\s+/).join(".")}` : "";
    const id = el.id ? `#${el.id}` : "";
    return `${el.tagName.toLowerCase()}${id}${cls}`;
  };
  const sample = (text: string) => (text.length > 48 ? `${text.slice(0, 48)}…` : text);

  if (document.documentElement.scrollWidth > vw) {
    findings.push({ kind: "sideways", where: "html", detail: `scrollWidth ${document.documentElement.scrollWidth} > ${vw}` });
  }

  const hidden = (el: Element) => {
    if (el.closest(".visually-hidden, [hidden]")) return true;
    const s = getComputedStyle(el);
    if (s.visibility !== "visible" || s.display === "none") return true;
    const r = el.getBoundingClientRect();
    return r.width < 1 || r.height < 1;
  };
  const blockOf = (node: Node): Element | null => {
    let el = node.parentElement;
    while (el && getComputedStyle(el).display.startsWith("inline") && !el.matches(CONTROLS)) el = el.parentElement;
    return el;
  };

  // Text nodes grouped by their block.
  const blocks = new Map<Element, Text[]>();
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n = walker.nextNode(); n; n = walker.nextNode()) {
    const text = n as Text;
    // Option text is not drawn in the page; measureOptions() and the test's field check cover it.
    if (!text.data.trim() || !text.parentElement || text.parentElement.closest("script, style, option, select, title")) continue;
    const block = blockOf(text);
    if (!block || hidden(block)) continue;
    if (!blocks.has(block)) blocks.set(block, []);
    blocks.get(block)!.push(text);
  }

  const range = document.createRange();
  for (const [block, texts] of blocks) {
    const box = block.getBoundingClientRect();
    // One entry per drawn character: its line (by vertical overlap) and horizontal extent.
    const lines: Array<{ top: number; bottom: number; chars: number; text: string }> = [];
    let left = Infinity, right = -Infinity;
    for (const t of texts) {
      for (let i = 0; i < t.data.length; i++) {
        const ch = t.data[i];
        range.setStart(t, i);
        range.setEnd(t, i + 1);
        const rects = range.getClientRects();
        if (!rects.length) continue; // collapsed white space
        const r = rects[0];
        if (r.width === 0 && /\s/.test(ch)) continue;
        left = Math.min(left, r.left);
        right = Math.max(right, r.right);
        const mid = (r.top + r.bottom) / 2;
        let line = lines.find((l) => mid > l.top && mid < l.bottom);
        if (!line) {
          line = { top: r.top, bottom: r.bottom, chars: 0, text: "" };
          lines.push(line);
        }
        line.chars += 1;
        line.text += ch;
      }
    }
    if (!lines.length) continue;
    const all = texts.map((t) => t.data).join("").replace(/\s+/g, " ").trim();
    const label = `${where(block)} "${sample(all)}"`;

    const row = block.closest("[data-scroll-row]");
    const swiped = row && ["auto", "scroll"].includes(getComputedStyle(row).overflowX) ? row : null;
    if (!swiped && (left < -0.5 || right > vw + 0.5)) findings.push({ kind: "outside", where: label, detail: `text spans ${Math.round(left)}..${Math.round(right)} of 0..${vw}` });
    if (left < box.left - 1 || right > box.right + 1) {
      findings.push({ kind: "overflow", where: label, detail: `text ${Math.round(left)}..${Math.round(right)} outside its box ${Math.round(box.left)}..${Math.round(box.right)}` });
    }
    // Cut by an ancestor (or itself) that hides overflow.
    for (let el: Element | null = block; el && el !== document.body; el = el.parentElement) {
      if (el === swiped) continue;
      const s = getComputedStyle(el);
      if (s.overflowX === "visible" && s.overflowY === "visible" && s.textOverflow === "clip") continue;
      if (el.scrollWidth > el.clientWidth + 1 || (s.overflowY !== "visible" && el.scrollHeight > el.clientHeight + 1)) {
        findings.push({ kind: "clipped", where: label, detail: `${where(el)} ${el.scrollWidth}x${el.scrollHeight} in ${el.clientWidth}x${el.clientHeight}` });
        break;
      }
    }
    const trimmed = lines.map((l) => l.text.trim().length);
    if (block.matches(CONTROLS) || block.closest(CONTROLS)) {
      if (lines.length > 1) findings.push({ kind: "wrapped", where: label, detail: `${lines.length} lines` });
    } else {
      const longest = Math.max(...trimmed);
      if (longest > maxChars) findings.push({ kind: "long", where: label, detail: `${longest} characters on one line (max ${maxChars})` });
    }
  }
  return findings;
}

/**
 * Every option of each visible <select>, drawn off to the side in the select's own font, as it
 * would be shown once chosen: it must fit the select's content box (its end padding keeps the
 * chevron's room). The drawn copies stay in the page, marked data-option-probe, so the caller can
 * ask which font drew them; removeOptionProbes() takes them away.
 */
export function measureOptions(): TextFinding[] {
  const findings: TextFinding[] = [];
  for (const select of document.querySelectorAll("select")) {
    const s = getComputedStyle(select);
    const r = select.getBoundingClientRect();
    if (s.display === "none" || s.visibility !== "visible" || r.width < 1 || select.closest(".visually-hidden, [hidden]")) continue;
    const room = select.clientWidth - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight);
    for (const option of select.options) {
      const probe = document.createElement("span");
      probe.setAttribute("data-option-probe", "");
      probe.dir = s.direction;
      probe.textContent = option.text;
      Object.assign(probe.style, {
        position: "absolute", visibility: "hidden", whiteSpace: "pre", insetBlockStart: "0", insetInlineStart: "0",
        font: s.font, letterSpacing: s.letterSpacing, fontFeatureSettings: s.fontFeatureSettings,
      });
      select.parentElement!.appendChild(probe);
      const width = probe.getBoundingClientRect().width;
      if (width > room + 0.5) {
        findings.push({ kind: "clipped", axis: "x", where: `select#${select.id} option "${option.text}"`, detail: `${Math.round(width)}px of text in ${Math.round(room)}px` });
      }
    }
  }
  return findings;
}

export function removeOptionProbes(): void {
  document.querySelectorAll("[data-option-probe]").forEach((el) => el.remove());
}
