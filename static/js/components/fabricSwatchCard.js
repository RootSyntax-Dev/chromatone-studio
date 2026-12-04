/**
 * Luxury Fabric Swatch Card Component
 * Renders a high-end woven linen/cotton color swatch card with exact Color Name,
 * HEX code, 1-click Copy HEX button, and a concise 1-line styling/clash note.
 */

function normalizeHex(hexColor) {
  if (typeof hexColor !== "string") return "#1B365D";
  const cleaned = hexColor.trim().toUpperCase();
  if (/^#[0-9A-F]{6}$/.test(cleaned)) return cleaned;
  if (/^[0-9A-F]{6}$/.test(cleaned)) return `#${cleaned}`;
  if (/^#[0-9A-F]{3}$/.test(cleaned)) {
    const [, r, g, b] = cleaned;
    return `#${r}${r}${g}${g}${b}${b}`;
  }
  return "#1B365D";
}

function getRelativeLuminance(hex) {
  const r = parseInt(hex.slice(1, 3), 16) / 255;
  const g = parseInt(hex.slice(3, 5), 16) / 255;
  const b = parseInt(hex.slice(5, 7), 16) / 255;
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

export async function copyHexToClipboard(hex, buttonEl = null) {
  const normalized = normalizeHex(hex);
  let copied = false;

  try {
    if (navigator.clipboard && typeof navigator.clipboard.writeText === "function") {
      await navigator.clipboard.writeText(normalized);
      copied = true;
    }
  } catch {
    copied = false;
  }

  if (!copied) {
    const helper = document.createElement("textarea");
    helper.value = normalized;
    helper.setAttribute("readonly", "");
    helper.style.position = "fixed";
    helper.style.opacity = "0";
    document.body.appendChild(helper);
    helper.select();
    try {
      copied = document.execCommand("copy");
    } catch {
      copied = false;
    }
    helper.remove();
  }

  if (buttonEl && copied) {
    const prevText = buttonEl.dataset.defaultLabel || buttonEl.textContent;
    buttonEl.dataset.defaultLabel = prevText;
    buttonEl.textContent = "Copied!";
    buttonEl.classList.add("is-copied");

    clearTimeout(Number(buttonEl.dataset.resetTimerId));
    const timerId = window.setTimeout(() => {
      buttonEl.textContent = prevText;
      buttonEl.classList.remove("is-copied");
    }, 1500);
    buttonEl.dataset.resetTimerId = String(timerId);
  }

  return copied;
}

/**
 * Render a luxury fabric swatch card.
 * @param {{ name: string, hex: string, note?: string }} swatch
 * @param {{ variant?: 'suit' | 'avoid', fallbackNote?: string }} [options]
 * @returns {HTMLElement}
 */
export function renderFabricSwatchCard(swatch, options = {}) {
  const hex = normalizeHex(swatch?.hex);
  const name = swatch?.name || hex;
  const variant = options.variant === "avoid" ? "avoid" : "suit";
  const noteText = (swatch?.note || "").trim() || options.fallbackNote || "";
  const isLightBlock = getRelativeLuminance(hex) > 0.82;

  const card = document.createElement("article");
  card.className = `luxury-swatch-card luxury-swatch-${variant}`;
  card.dataset.hex = hex;

  // Large rounded color block with subtle woven linen/cotton texture
  const block = document.createElement("div");
  block.className = "luxury-swatch-block";
  if (isLightBlock) {
    block.classList.add("is-light-fabric");
  }
  block.style.backgroundColor = hex;

  const weaveOverlay = document.createElement("div");
  weaveOverlay.className = "luxury-swatch-weave";
  weaveOverlay.setAttribute("aria-hidden", "true");

  const statusBadge = document.createElement("span");
  statusBadge.className = `luxury-swatch-badge is-${variant}`;
  statusBadge.textContent = variant === "suit" ? "✓" : "✕";
  statusBadge.setAttribute(
    "aria-label",
    variant === "suit" ? "Recommended shade" : "Color to avoid"
  );

  block.append(weaveOverlay, statusBadge);

  // Details footer
  const body = document.createElement("div");
  body.className = "luxury-swatch-body";

  const titleRow = document.createElement("div");
  titleRow.className = "luxury-swatch-head";

  const nameEl = document.createElement("h4");
  nameEl.className = "luxury-swatch-name";
  nameEl.textContent = name;

  const hexRow = document.createElement("div");
  hexRow.className = "luxury-swatch-hex-row";

  const hexCode = document.createElement("code");
  hexCode.className = "luxury-swatch-hex";
  hexCode.textContent = hex;

  const copyBtn = document.createElement("button");
  copyBtn.type = "button";
  copyBtn.className = "btn-copy-hex";
  copyBtn.textContent = "Copy HEX";
  copyBtn.setAttribute("aria-label", `Copy ${hex} for ${name}`);
  copyBtn.addEventListener("click", () => {
    copyHexToClipboard(hex, copyBtn);
  });

  hexRow.append(hexCode, copyBtn);
  titleRow.append(nameEl, hexRow);

  const noteEl = document.createElement("p");
  noteEl.className = "luxury-swatch-note";
  noteEl.textContent = noteText;

  body.append(titleRow, noteEl);
  card.append(block, body);
  return card;
}
