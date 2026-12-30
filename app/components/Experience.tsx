"use client";

import dynamic from "next/dynamic";
import { Component, useCallback, useEffect, useRef, useState, type ReactNode } from "react";

import { LAST, live, SECTIONS, speed } from "./3d/story";

const Scene = dynamic(() => import("./3d/Scene"), { ssr: false });

/** Without WebGL the page keeps its text and shows a picture of the car. */
class Fallback extends Component<{ children: ReactNode; onFail: () => void }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidCatch() { this.props.onFail(); }
  render() { return this.state.failed ? null : this.props.children; }
}

export default function Experience() {
  const [state, setState] = useState<"wait" | "ready" | "still">("wait"), [percent, setPercent] = useState(0);
  const dot = useRef<SVGCircleElement>(null), path = useRef<SVGPathElement>(null);
  const ready = useCallback(() => setState("ready"), []), fail = useCallback(() => setState("still"), []);

  useEffect(() => {
    const calm = window.matchMedia("(prefers-reduced-motion: reduce)");
    const setCalm = () => { live.calm = calm.matches; };
    setCalm();
    calm.addEventListener("change", setCalm);
    const sections = SECTIONS.map((id) => document.getElementById(id)!), texts = sections.map((el) => el.querySelector<HTMLElement>("[data-text]"));
    let middles: number[] = [], frame = 0;
    const measure = () => { middles = sections.map((el) => el.offsetTop + el.offsetHeight / 2); middles[0] = innerHeight / 2; middles[LAST] = document.documentElement.scrollHeight - innerHeight / 2; read(); };
    const read = () => {
      const y = scrollY + innerHeight / 2;
      let i = 0;
      while (i < LAST - 1 && y > middles[i + 1]) i++;
      live.target = Math.min(LAST, Math.max(0, i + (y - middles[i]) / (middles[i + 1] - middles[i])));
    };
    const digits = document.querySelector<HTMLElement>("[data-speed]"), length = path.current!.getTotalLength();
    let shown = -1;
    const draw = () => {
      frame = requestAnimationFrame(draw);
      if (document.documentElement.dataset.scene !== "on") live.s = live.target;
      if (live.s === shown) return;
      shown = live.s;
      texts.forEach((el, i) => {
        if (!el) return;
        // The last words wait until the car has nearly stopped.
        const away = Math.abs(live.s - i), show = Math.min(1, Math.max(0, ((i === LAST ? 0.2 : 0.5) - away) / 0.16));
        el.style.opacity = show.toFixed(3);
        el.style.visibility = show < 0.01 ? "hidden" : "visible";
      });
      const p = path.current!.getPointAtLength((live.s / LAST) * length);
      dot.current!.setAttribute("cx", String(p.x));
      dot.current!.setAttribute("cy", String(p.y));
      if (digits) {
        const v = speed(live.s);
        digits.textContent = String(Math.round(v));
        digits.style.fontStretch = `${50 + (v / 330) * 100}%`;
      }
    };
    measure();
    live.s = live.target;
    draw();
    addEventListener("scroll", read, { passive: true });
    const sizes = new ResizeObserver(measure);
    sizes.observe(document.body);
    return () => { cancelAnimationFrame(frame); removeEventListener("scroll", read); sizes.disconnect(); calm.removeEventListener("change", setCalm); };
  }, []);

  useEffect(() => {
    document.documentElement.dataset.scene = state === "ready" ? "on" : state === "still" ? "still" : "wait";
    // A graphics card that never answers must not leave the visitor waiting.
    if (state !== "wait") return;
    const canvas = document.createElement("canvas");
    if (!canvas.getContext("webgl2")) { const t = setTimeout(fail, 0); return () => clearTimeout(t); }
  }, [state, fail]);

  return (
    <>
      <div className="sky" aria-hidden="true" />
      {state !== "still" && <Fallback onFail={fail}><Scene onReady={ready} onProgress={setPercent} /></Fallback>}
      {/* eslint-disable-next-line @next/next/no-img-element */}
      {state === "still" && <img src="/aether-07.jpg" alt="The Aether 07 racing car" className="still" />}
      {state === "wait" && <p className="loading" role="status">Loading the car, {Math.round(percent)}%</p>}
      <svg className="lap" viewBox="-4 -4 128 88" aria-hidden="true">
        <path ref={path} d="M16 62 L70 62 C84 62 80 48 92 46 C108 43 116 34 108 22 C102 12 90 14 84 22 C78 31 68 30 62 22 C54 11 40 4 26 8 C10 12 4 26 14 34 C22 40 34 34 38 42 C41 49 30 50 18 50 C6 50 4 62 16 62 Z" />
        <circle ref={dot} r="3.6" cx="16" cy="62" />
      </svg>
    </>
  );
}
