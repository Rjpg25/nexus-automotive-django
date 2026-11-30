"use strict";
(() => {
  const canvas = document.getElementById("core-chart");
  const dataElement = document.getElementById("core-chart-data");
  if (!canvas || !dataElement) return;
  const data = JSON.parse(dataElement.textContent);
  const select = document.getElementById("core-chart-company");
  const context = canvas.getContext("2d");
  if (!context) return;
  function draw() {
    const row = select.value === "total" ? data : data.empresas[Number(select.value)];
    if (!row) return;
    const rect = canvas.getBoundingClientRect();
    const ratio = window.devicePixelRatio || 1;
    canvas.width = Math.max(1, Math.round(rect.width * ratio));
    canvas.height = Math.max(1, Math.round(rect.height * ratio));
    context.setTransform(ratio, 0, 0, ratio, 0, 0);
    const w = rect.width, h = rect.height, left = 45, right = 25, top = 17, bottom = 35;
    context.clearRect(0, 0, w, h);
    const step = Math.max(1, Math.ceil(Math.max(0, ...row.actual, ...row.anterior) / 4));
    const max = step * 4;
    const x = i => left + (w - left - right) * i / Math.max(1, data.etiquetas.length - 1);
    const y = n => top + (h - top - bottom) * (1 - n / max);
    context.font = "11px system-ui";
    for (let i = 0; i <= 4; i++) {
      const value = max * i / 4;
      context.strokeStyle = "#ffffff12";
      context.beginPath(); context.moveTo(left, y(value)); context.lineTo(w - right, y(value)); context.stroke();
      context.fillStyle = "#9ca7ba"; context.textAlign = "right";
      context.fillText(String(Math.round(value)), left - 10, y(value) + 4);
    }
    context.textAlign = "center";
    const labelEvery = w < 600 && data.etiquetas.length > 6 ? Math.ceil(data.etiquetas.length / 4) : 1;
    data.etiquetas.forEach((label, i) => {
      if (i % labelEvery && i !== data.etiquetas.length - 1) return;
      context.fillText(label, x(i), h - 10);
    });
    [[row.anterior, "#9ca8be"], [row.actual, "#f15a72"]].forEach(([values, color]) => {
      context.strokeStyle = color; context.lineWidth = 2.5; context.beginPath();
      values.forEach((v, i) => i ? context.lineTo(x(i), y(v)) : context.moveTo(x(i), y(v)));
      context.stroke();
      context.fillStyle = color;
      values.forEach((v, i) => { context.beginPath(); context.arc(x(i), y(v), 3.5, 0, Math.PI * 2); context.fill(); });
    });
  }
  select.addEventListener("change", draw);
  if (window.ResizeObserver) new ResizeObserver(draw).observe(canvas.parentElement);
  else window.addEventListener("resize", draw);
  draw();
})();
