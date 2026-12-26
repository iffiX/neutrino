/** The largest count of canvas pixels per CSS pixel, on each axis. */
const MAX_PIXEL_RATIO = 1.5;

/** The largest count of canvas pixels. */
const MAX_PIXELS = 2_400_000;

/** The time of the one frame drawn under reduced motion, in seconds. */
const STILL_TIME = 24;

/** The gap between two frames that counts as slow, in milliseconds. */
const SLOW_GAP = 42;

/** The count of slow frames that shrinks the canvas. */
const SLOW_FRAMES = 30;

/** The share of its pixels per axis a shrink leaves the canvas. */
const SHRINK = 0.7;

/** The least share of its pixels per axis the canvas shrinks to. */
const MIN_DETAIL = 0.45;

/** One triangle that covers the canvas. */
const CORNERS = new Float32Array([-1, -1, 3, -1, -1, 3]);

const VERTEX = `
attribute vec2 a_corner;

void main() {
  gl_Position = vec4(a_corner, 0.0, 1.0);
}
`;

/** The uniforms every backdrop shader reads. */
interface BackdropUniforms {
  /** Canvas size, in canvas pixels. */
  size: WebGLUniformLocation | null;
  /** Canvas pixels per CSS pixel. */
  ratio: WebGLUniformLocation | null;
  /** Seconds since the page loaded. */
  time: WebGLUniformLocation | null;
}

function compile(
  gl: WebGLRenderingContext,
  kind: number,
  source: string,
): WebGLShader | null {
  const shader = gl.createShader(kind);
  if (!shader) {
    return null;
  }
  gl.shaderSource(shader, source);
  gl.compileShader(shader);
  return gl.getShaderParameter(shader, gl.COMPILE_STATUS) ? shader : null;
}

function link(
  gl: WebGLRenderingContext,
  fragment: string,
): BackdropUniforms | null {
  const vertexShader = compile(gl, gl.VERTEX_SHADER, VERTEX);
  const fragmentShader = compile(gl, gl.FRAGMENT_SHADER, fragment);
  const program = gl.createProgram();
  if (!vertexShader || !fragmentShader || !program) {
    return null;
  }
  gl.attachShader(program, vertexShader);
  gl.attachShader(program, fragmentShader);
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
    return null;
  }
  gl.useProgram(program);
  gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
  gl.bufferData(gl.ARRAY_BUFFER, CORNERS, gl.STATIC_DRAW);
  const corner = gl.getAttribLocation(program, "a_corner");
  gl.enableVertexAttribArray(corner);
  gl.vertexAttribPointer(corner, 2, gl.FLOAT, false, 0, 0);
  return {
    size: gl.getUniformLocation(program, "u_size"),
    ratio: gl.getUniformLocation(program, "u_ratio"),
    time: gl.getUniformLocation(program, "u_time"),
  };
}

/**
 * Draws a fragment shader over a canvas, a frame at a time while the canvas
 * is on screen in a visible tab. Under reduced motion it draws one still frame.
 * A run of slow frames shrinks the canvas.
 *
 * The shader reads `u_size`, `u_ratio` and `u_time`. The canvas gets the class
 * `is-drawn` with its first frame.
 *
 * @returns The function that stops the drawing and frees the context.
 */
export function runBackdrop(
  canvas: HTMLCanvasElement,
  fragment: string,
): () => void {
  const gl = canvas.getContext("webgl", {
    alpha: false,
    antialias: false,
    depth: false,
    stencil: false,
    powerPreference: "low-power",
  });
  if (!gl) {
    return () => {};
  }
  const context = gl;
  const stillQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  let uniforms = link(context, fragment);
  let frame = 0;
  let isOnScreen = false;
  let detail = 1;
  let lastStep = 0;
  let slowFrames = 0;

  function resize(): void {
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    const ratio =
      detail *
      Math.min(
        window.devicePixelRatio || 1,
        MAX_PIXEL_RATIO,
        Math.sqrt(MAX_PIXELS / Math.max(1, width * height)),
      );
    canvas.width = Math.max(1, Math.round(width * ratio));
    canvas.height = Math.max(1, Math.round(height * ratio));
    context.viewport(0, 0, canvas.width, canvas.height);
    context.uniform2f(uniforms?.size ?? null, canvas.width, canvas.height);
    context.uniform1f(uniforms?.ratio ?? null, ratio);
  }

  function draw(): void {
    if (!uniforms || context.isContextLost()) {
      return;
    }
    const seconds = stillQuery.matches ? STILL_TIME : performance.now() / 1000;
    context.uniform1f(uniforms.time, seconds);
    context.drawArrays(context.TRIANGLES, 0, 3);
    canvas.classList.add("is-drawn");
  }

  function step(now: number): void {
    frame = 0;
    if (lastStep && now - lastStep > SLOW_GAP) {
      slowFrames += 1;
    } else {
      slowFrames = Math.max(0, slowFrames - 1);
    }
    lastStep = now;
    if (slowFrames >= SLOW_FRAMES && detail > MIN_DETAIL) {
      detail = Math.max(MIN_DETAIL, detail * SHRINK);
      slowFrames = 0;
      resize();
    }
    draw();
    play();
  }

  function play(): void {
    const isMoving = isOnScreen && !document.hidden && !stillQuery.matches;
    if (isMoving && !frame) {
      frame = window.requestAnimationFrame(step);
    } else if (!isMoving) {
      window.cancelAnimationFrame(frame);
      frame = 0;
      lastStep = 0;
    }
  }

  function redraw(): void {
    resize();
    draw();
    play();
  }

  function onLost(event: Event): void {
    event.preventDefault();
    uniforms = null;
  }

  function onRestored(): void {
    uniforms = link(context, fragment);
    redraw();
  }

  const sizeWatch = new ResizeObserver(redraw);
  const screenWatch = new IntersectionObserver((entries) => {
    isOnScreen = entries[entries.length - 1].isIntersecting;
    play();
  });
  sizeWatch.observe(canvas);
  screenWatch.observe(canvas);
  document.addEventListener("visibilitychange", play);
  stillQuery.addEventListener("change", redraw);
  canvas.addEventListener("webglcontextlost", onLost);
  canvas.addEventListener("webglcontextrestored", onRestored);

  return () => {
    isOnScreen = false;
    play();
    sizeWatch.disconnect();
    screenWatch.disconnect();
    document.removeEventListener("visibilitychange", play);
    stillQuery.removeEventListener("change", redraw);
    canvas.removeEventListener("webglcontextlost", onLost);
    canvas.removeEventListener("webglcontextrestored", onRestored);
    context.getExtension("WEBGL_lose_context")?.loseContext();
  };
}
