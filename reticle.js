"use strict";

// Draw an illustrative sample on a transparent 160 × 160 canvas.
// Scale complete reference pixels so the center and arm edges stay aligned.
function drawReticle(canvas, settings) {
  const ctx = canvas.getContext("2d");
  const { shape, size, opacity, color, outline, thickness, gap, resolution } = settings;
  const scale = resolution / 1080;
  const factor = size / 100;
  ctx.clearRect(0, 0, canvas.width, canvas.height);
  // Apply opacity once to the combined outline and fill.
  canvas.style.opacity = opacity / 100;
  ctx.save();
  ctx.translate(canvas.width / 2, canvas.height / 2);
  ctx.scale(scale, scale);

  if (shape === "dot") {
    const radius = 3 * factor;
    const disk = (r, fill) => {
      ctx.beginPath();
      ctx.arc(0, 0, r, 0, 2 * Math.PI);
      ctx.fillStyle = fill;
      ctx.fill();
    };
    if (outline) disk(radius + 1, "black");
    disk(radius, color);
  } else {
    // Odd widths center on a pixel, even widths between pixels.
    const offset = ((thickness * scale) % 2) / (2 * scale);
    ctx.translate(offset, offset);
    const length = Math.round(6 * factor);
    const inner = thickness / 2 + 2 + Math.round(gap * factor / 20);
    const arm = (x, y, w, h) => {
      if (outline) {
        ctx.fillStyle = "black";
        ctx.fillRect(x - 1, y - 1, w + 2, h + 2);
      }
      ctx.fillStyle = color;
      ctx.fillRect(x, y, w, h);
    };
    for (const start of [inner, -inner - length]) {
      arm(start, -thickness / 2, length, thickness);
      arm(-thickness / 2, start, thickness, length);
    }
  }
  ctx.restore();
}
