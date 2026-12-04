/**
 * Infographic Report Dashboard Component (#report-card)
 * Renders the luxury editorial Personal Color & Style Analysis dossier:
 * - Top Header: clean unedited user portrait, title, season pill, tags, Your Features,
 *   What This Means?, and Your Best Color Palette circular swatches.
 * - Swatch Sections:
 *   1) Best Colors to Wear (Dark & Rich Shades, Light & Soft Shades, Versatile Neutrals)
 *   2) Colors to Avoid (with undertone clash notes)
 * - Bottom Grid: Quick Tips, Best Fabrics & Accessories, Fashion Tips for Your Build,
 *   and full-width dark navy Final Verdict banner.
 */

import { copyHexToClipboard, renderFabricSwatchCard } from "./fabricSwatchCard.js";

function renderSwatchGrid(containerId, swatches, { variant, fallbackNote }) {
  const container = document.getElementById(containerId);
  if (!container) return;

  container.innerHTML = "";
  swatches.forEach((swatch) => {
    container.appendChild(
      renderFabricSwatchCard(swatch, {
        variant,
        fallbackNote,
      })
    );
  });
}

export function updateReportPortrait(portraitUrl) {
  const imgEl = document.getElementById("report-portrait-img");
  const placeholderEl = document.getElementById("report-portrait-placeholder");
  if (!imgEl || !placeholderEl) return;

  if (portraitUrl) {
    imgEl.src = portraitUrl;
    imgEl.classList.remove("is-hidden");
    placeholderEl.classList.add("is-hidden");
  } else {
    imgEl.removeAttribute("src");
    imgEl.classList.add("is-hidden");
    placeholderEl.classList.remove("is-hidden");
  }
}

export function renderReportCard(result, options = {}) {
  const { portraitUrl = null } = options;

  const statusPill = document.getElementById("report-status-pill");
  const seasonBadge = document.getElementById("report-season-badge");
  const tagsRow = document.getElementById("report-tags-row");
  const featuresList = document.getElementById("report-features-list");
  const meansList = document.getElementById("report-means-list");
  const bestPaletteEl = document.getElementById("report-best-palette");
  const avoidSubtitleEl = document.getElementById("report-avoid-subtitle");

  const quickTipsList = document.getElementById("report-quick-tips");
  const fabricsList = document.getElementById("report-fabrics-list");
  const accessoriesList = document.getElementById("report-accessories-list");
  const buildEstimatePill = document.getElementById("report-build-estimate");
  const buildTipsList = document.getElementById("report-build-tips");
  const finalVerdictEl = document.getElementById("report-final-verdict");

  updateReportPortrait(portraitUrl);

  if (statusPill) {
    statusPill.textContent = `Personalized Dossier • ${result.season}`;
    statusPill.classList.add("is-personalized");
  }

  if (seasonBadge) {
    seasonBadge.textContent = result.season || "—";
  }

  if (tagsRow) {
    tagsRow.innerHTML = "";
    (result.tags || []).forEach((tag) => {
      const pill = document.createElement("span");
      pill.className = "report-trait-pill";
      pill.textContent = tag;
      tagsRow.appendChild(pill);
    });
  }

  const undertoneLabel = result.features?.undertone || "observed";

  if (featuresList) {
    featuresList.innerHTML = "";
    const features = result.features || {};
    const rows = [
      ["Undertone", features.undertone || "—"],
      ["Contrast", features.contrast || "—"],
      ["Face Shape", features.face_shape || "—"],
      ["Hair & Eyes", features.hair_eye_summary || "—"],
      ["Build", features.build_estimate || "—"],
    ];

    rows.forEach(([label, value]) => {
      const li = document.createElement("li");
      const dt = document.createElement("span");
      dt.className = "feature-key";
      dt.textContent = label;
      const dd = document.createElement("span");
      dd.className = "feature-val";
      dd.textContent = value;
      li.append(dt, dd);
      featuresList.appendChild(li);
    });
  }

  if (meansList) {
    meansList.innerHTML = "";
    (result.what_this_means || []).forEach((bullet) => {
      const li = document.createElement("li");
      li.textContent = bullet;
      meansList.appendChild(li);
    });
  }

  if (bestPaletteEl) {
    bestPaletteEl.innerHTML = "";
    (result.best_palette_hex || []).forEach((hex) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "palette-circle-swatch";
      btn.style.backgroundColor = hex;
      btn.title = `Click to copy ${hex}`;
      btn.setAttribute("aria-label", `Copy palette color ${hex}`);
      btn.addEventListener("click", () => {
        copyHexToClipboard(hex, null);
        btn.classList.add("is-copied");
        btn.title = `Copied ${hex}!`;
        window.setTimeout(() => {
          btn.classList.remove("is-copied");
          btn.title = `Click to copy ${hex}`;
        }, 1200);
      });
      bestPaletteEl.appendChild(btn);
    });
  }

  if (avoidSubtitleEl) {
    avoidSubtitleEl.textContent = `These shades clash with your ${undertoneLabel.toLowerCase()} undertone and reduce facial clarity.`;
  }

  // Luxury Fabric Swatch Sections
  renderSwatchGrid("report-dark-swatches", result.dark_colors || [], {
    variant: "suit",
    fallbackNote: `Anchors your ${result.season} contrast & sharpens features.`,
  });
  renderSwatchGrid("report-light-swatches", result.light_colors || [], {
    variant: "suit",
    fallbackNote: `Brings clean luminance near your ${undertoneLabel.toLowerCase()} skin.`,
  });
  renderSwatchGrid("report-versatile-swatches", result.versatile_colors || [], {
    variant: "suit",
    fallbackNote: `Effortless everyday neutral for ${result.season} wardrobes.`,
  });
  renderSwatchGrid("report-avoid-swatches", result.colors_to_avoid || [], {
    variant: "avoid",
    fallbackNote: `Clashes with your ${undertoneLabel.toLowerCase()} undertone & dulls skin.`,
  });

  // Bottom Grid
  if (quickTipsList) {
    quickTipsList.innerHTML = "";
    (result.clothing_types || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      quickTipsList.appendChild(li);
    });
  }

  if (fabricsList) {
    fabricsList.innerHTML = "";
    (result.best_fabrics || []).forEach((fabric) => {
      const chip = document.createElement("span");
      chip.className = "fabric-chip";

      const dot = document.createElement("span");
      dot.className = "fabric-chip-dot";
      dot.style.backgroundColor = fabric.hex;
      dot.setAttribute("aria-hidden", "true");

      const name = document.createElement("span");
      name.textContent = fabric.name;

      chip.title = `${fabric.name} (${fabric.hex})`;
      chip.append(dot, name);
      fabricsList.appendChild(chip);
    });
  }

  if (accessoriesList) {
    accessoriesList.innerHTML = "";
    (result.accessories || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      accessoriesList.appendChild(li);
    });
  }

  if (buildEstimatePill) {
    buildEstimatePill.textContent =
      result.features?.build_estimate || "Balanced proportions";
  }

  if (buildTipsList) {
    buildTipsList.innerHTML = "";
    (result.fashion_tips || []).forEach((tip) => {
      const li = document.createElement("li");
      li.textContent = tip;
      buildTipsList.appendChild(li);
    });
  }

  if (finalVerdictEl) {
    finalVerdictEl.textContent = result.final_verdict || "";
  }
}
