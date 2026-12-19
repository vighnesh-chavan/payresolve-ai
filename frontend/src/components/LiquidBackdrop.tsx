import React, { useEffect, useRef } from "react";

/**
 * Coditas-inspired 60fps cursor-reactive liquid fluid canvas.
 * Deep obsidian backdrop with luminous cobalt-blue and cyan wave ribbons
 * plus a soft radial light bloom that bends and ripples with spring physics.
 */
export function LiquidBackdrop() {
  const canvasRef = useRef<HTMLCanvasElement | null>(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const prefersReduced =
      typeof window !== "undefined" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    let width = 0;
    let height = 0;
    let dpr = Math.min(window.devicePixelRatio || 1, 2);
    let rafId = 0;
    let time = 0;

    // Spring-smoothed pointer position (normalized 0..1)
    const target = { x: 0.5, y: 0.68 };
    const mouse = { x: 0.5, y: 0.68 };
    const vel = { x: 0, y: 0 };

    function resize() {
      if (!canvas) return;
      const rect = canvas.parentElement?.getBoundingClientRect();
      width = rect ? rect.width : window.innerWidth;
      height = rect ? rect.height : window.innerHeight;
      dpr = Math.min(window.devicePixelRatio || 1, 2);
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx!.setTransform(dpr, 0, 0, dpr, 0, 0);
    }

    function onPointerMove(e: PointerEvent) {
      if (!canvas) return;
      const rect = canvas.getBoundingClientRect();
      const nx = (e.clientX - rect.left) / Math.max(rect.width, 1);
      const ny = (e.clientY - rect.top) / Math.max(rect.height, 1);
      target.x = Math.max(0, Math.min(1, nx));
      target.y = Math.max(0, Math.min(1, ny));
    }

    function drawFrame() {
      if (!ctx) return;

      // Smooth spring interpolation toward cursor
      const dx = target.x - mouse.x;
      const dy = target.y - mouse.y;
      vel.x = vel.x * 0.84 + dx * 0.045;
      vel.y = vel.y * 0.84 + dy * 0.045;
      mouse.x += vel.x;
      mouse.y += vel.y;

      const mx = mouse.x * width;
      const my = mouse.y * height;
      const speed = Math.min(Math.hypot(vel.x, vel.y) * 18, 1);

      // Base deep obsidian gradient
      const bgGrad = ctx.createLinearGradient(0, 0, 0, height);
      bgGrad.addColorStop(0, "#050914");
      bgGrad.addColorStop(0.65, "#07122B");
      bgGrad.addColorStop(1, "#0C2152");
      ctx.fillStyle = bgGrad;
      ctx.fillRect(0, 0, width, height);

      // Bottom sapphire ambient glow (Coditas signature floor light)
      const floorGlow = ctx.createRadialGradient(
        width * 0.5 + (mouse.x - 0.5) * width * 0.35,
        height * 0.96,
        20,
        width * 0.5,
        height * 0.92,
        Math.max(width, height) * 0.65
      );
      floorGlow.addColorStop(0, "rgba(75, 139, 255, 0.52)");
      floorGlow.addColorStop(0.35, "rgba(37, 99, 235, 0.24)");
      floorGlow.addColorStop(0.75, "rgba(15, 42, 110, 0.08)");
      floorGlow.addColorStop(1, "rgba(5, 9, 20, 0)");
      ctx.fillStyle = floorGlow;
      ctx.fillRect(0, 0, width, height);

      // Flowing silk wave ribbons reacting organically to cursor movement (no circular spotlight blob)
      const ribbons = 16;
      const steps = 64;
      for (let r = 0; r < ribbons; r++) {
        const ratio = r / (ribbons - 1);
        const alpha = 0.055 + (1 - Math.abs(ratio - 0.5) * 2) * 0.11;
        ctx.beginPath();
        ctx.strokeStyle =
          r % 3 === 0
            ? `rgba(56, 189, 248, ${alpha.toFixed(3)})`
            : `rgba(96, 165, 250, ${alpha.toFixed(3)})`;
        ctx.lineWidth = r % 4 === 0 ? 1.4 : 0.9;

        for (let s = 0; s <= steps; s++) {
          const u = s / steps;
          const baseX = u * width;
          const wave1 = Math.sin(u * 4.2 + time * 0.65 + r * 0.34) * (34 + r * 3.2);
          const wave2 = Math.cos(u * 2.5 - time * 0.42 + r * 0.22) * 22;
          let baseY = height * (0.18 + ratio * 0.72) + wave1 + wave2;

          // Liquid warp around the cursor
          const distX = baseX - mx;
          const distY = baseY - my;
          const dist = Math.hypot(distX, distY);
          const influenceRadius = Math.max(width, height) * 0.28;
          if (dist < influenceRadius) {
            const pull = Math.pow(1 - dist / influenceRadius, 2);
            const ripple = Math.sin(dist * 0.032 - time * 2.2) * 18 * pull;
            baseY += (distY >= 0 ? 1 : -1) * pull * (52 + speed * 45) + ripple;
          }

          if (s === 0) {
            ctx.moveTo(baseX, baseY);
          } else {
            ctx.lineTo(baseX, baseY);
          }
        }
        ctx.stroke();
      }

      if (!prefersReduced) {
        time += 0.018;
        rafId = requestAnimationFrame(drawFrame);
      }
    }

    resize();
    drawFrame();

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });

    return () => {
      cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
    };
  }, []);

  return (
    <canvas
      ref={canvasRef}
      aria-hidden="true"
      className="pointer-events-none absolute inset-0 h-full w-full"
    />
  );
}
