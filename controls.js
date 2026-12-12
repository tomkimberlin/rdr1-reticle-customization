"use strict";

const form = document.querySelector("form");
const canvas = document.querySelector("canvas");
const resolution = document.querySelector("#resolution");
const zoom = document.querySelector("#zoom");
const fields = form.elements;

for (const choice of fields.color) choice.style.backgroundColor = choice.value;

function render() {
  const shape = fields.shape.value;
  fields.arms.disabled = shape !== "classic";
  for (const output of form.querySelectorAll("output")) {
    const slider = fields[output.htmlFor[0]];
    const text = slider.value + "%";
    output.value = text;
    slider.setAttribute("aria-valuetext", text);
  }
  canvas.classList.toggle("large", zoom.checked);
  canvas.setAttribute("aria-label", [
    form.querySelector(".palette input:checked").parentElement.textContent,
    shape, fields.size.value + "% size,", fields.opacity.value + "% opacity,",
    fields.outline.checked ? "outlined" : "no outline",
    shape === "classic" ? "· " + fields.thickness.selectedOptions[0].text + " width, " + fields.gap.value + "% gap" : ""
  ].join(" ").trim());
  drawReticle(canvas, {
    shape,
    color: fields.color.value,
    size: fields.size.valueAsNumber,
    opacity: fields.opacity.valueAsNumber,
    outline: fields.outline.checked,
    thickness: Number(fields.thickness.value),
    gap: fields.gap.valueAsNumber,
    resolution: Number(resolution.value)
  });
}

form.addEventListener("input", render);
form.addEventListener("reset", () => setTimeout(render, 0));
resolution.addEventListener("input", render);
zoom.addEventListener("input", render);
render();
