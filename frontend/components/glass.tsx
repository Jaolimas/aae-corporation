"use client";
import { useEffect, useId, useRef } from "react";

type P = React.HTMLAttributes<HTMLElement> & { as?: "div" | "nav" | "aside"; depth?: number };
/** Liquid Glass. A borda desvia o que está atrás dela, como uma lente; onde o navegador não oferece esse desvio, fica só o vidro fosco. */
export function Glass({ as: Tag = "div", depth = 26, className = "", children, ...p }: P) {
  const ref = useRef<HTMLElement>(null), svg = useRef<SVGSVGElement>(null), id = `lens${useId().replace(/\W/g, "")}`;
  useEffect(() => {
    const el = ref.current!, f = svg.current!, brand = (navigator as unknown as { userAgentData?: { brands: { brand: string }[] } }).userAgentData?.brands.some((b) => b.brand === "Chromium");
    if (!brand || matchMedia("(pointer: coarse)").matches || matchMedia("(prefers-reduced-transparency: reduce)").matches) return;
    let last = "";
    const draw = () => {
      const w = Math.round(el.offsetWidth), h = Math.round(el.offsetHeight), key = `${w}x${h}`; if (!w || !h || key === last) return; last = key;
      const r = Math.min(parseFloat(getComputedStyle(el).borderTopLeftRadius) || 0, w / 2, h / 2), band = Math.min(depth, w / 2, h / 2), k = Math.min(1, 420 / Math.max(w, h)), cw = Math.max(2, Math.round(w * k)), ch = Math.max(2, Math.round(h * k)), c = document.createElement("canvas"); c.width = cw; c.height = ch; const g = c.getContext("2d")!, im = g.createImageData(cw, ch);
      for (let y = 0; y < ch; y++) for (let x = 0; x < cw; x++) {
        const px = (x + 0.5) / k - w / 2, py = (y + 0.5) / k - h / 2, qx = Math.abs(px) - (w / 2 - r), qy = Math.abs(py) - (h / 2 - r), o = Math.hypot(Math.max(qx, 0), Math.max(qy, 0)), d = r - o - Math.min(Math.max(qx, qy), 0), t = Math.max(0, 1 - Math.max(0, d) / band), s = t * t * t; // força só perto da borda
        let nx: number, ny: number; if (qx > 0 && qy > 0) { nx = (qx / (o || 1)) * Math.sign(px); ny = (qy / (o || 1)) * Math.sign(py); } else if (qx > qy) { nx = Math.sign(px); ny = 0; } else { nx = 0; ny = Math.sign(py); }
        const i = (y * cw + x) * 4; im.data[i] = 128 - nx * s * 127; im.data[i + 1] = 128 - ny * s * 127; im.data[i + 2] = 128; im.data[i + 3] = 255;
      }
      g.putImageData(im, 0, 0); const fe = f.querySelector("feImage")!; fe.setAttribute("href", c.toDataURL()); fe.setAttribute("width", String(w)); fe.setAttribute("height", String(h));
      el.style.setProperty("--lens", `blur(${el.closest(".on-scene") && el.offsetHeight > 120 ? 14 : 5}px) url(#${id}) blur(3px) saturate(175%)${el.closest(".on-scene") ? " brightness(.68)" : ""}`); el.classList.add("glass-lens");
    };
    const ro = new ResizeObserver(draw); ro.observe(el); return () => ro.disconnect();
  }, [id, depth]);
  return <Tag ref={ref as never} className={`glass ${className}`} {...p}>
    <svg ref={svg} aria-hidden width="0" height="0" className="absolute"><filter id={id} x="0" y="0" width="100%" height="100%" colorInterpolationFilters="sRGB"><feImage result="m" x="0" y="0" preserveAspectRatio="none" /><feDisplacementMap in="SourceGraphic" in2="m" scale="46" xChannelSelector="R" yChannelSelector="G" /></filter></svg>
    {children}</Tag>;
}
