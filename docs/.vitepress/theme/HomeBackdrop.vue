<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from "vue";
import { runBackdrop } from "./home_backdrop";

const props = defineProps<{
  /** The fragment shader the canvas draws. */
  fragment: string;
}>();

const canvas = ref<HTMLCanvasElement | null>(null);
let stop = (): void => {};

onMounted(() => {
  if (canvas.value) {
    stop = runBackdrop(canvas.value, props.fragment);
  }
});

onBeforeUnmount(() => {
  stop();
});
</script>

<template>
  <div class="home-backdrop" aria-hidden="true">
    <canvas ref="canvas" />
  </div>
</template>

<style>
/* The moving light behind the first screen, on black. */
.home-backdrop {
  position: absolute;
  inset: 0;
  overflow: hidden;
  background: #020305;
  pointer-events: none;
  contain: strict;
}

.home-backdrop canvas {
  display: block;
  width: 100%;
  height: 100%;
  opacity: 0;
  transition: opacity 1.4s ease;
}

.home-backdrop canvas.is-drawn {
  opacity: 1;
}

/* The fade from black into the page below. */
.home-backdrop::after {
  position: absolute;
  inset: 0;
  background: linear-gradient(
    to bottom,
    transparent 90%,
    var(--home-page) 100%
  );
  content: "";
}

@media (prefers-reduced-motion: reduce) {
  .home-backdrop canvas {
    transition: none;
  }
}
</style>
