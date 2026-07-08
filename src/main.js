const revealElements = document.querySelectorAll(".reveal");
const root = document.documentElement;
const prefersReducedMotion = window.matchMedia(
  "(prefers-reduced-motion: reduce)"
).matches;

const revealOnScroll = () => {
  const triggerBottom = window.innerHeight * 0.88;

  revealElements.forEach((element) => {
    const boxTop = element.getBoundingClientRect().top;
    if (boxTop < triggerBottom) {
      element.classList.add("is-visible");
    }
  });
};

const updateCursorGlow = (event) => {
  const x = Math.round((event.clientX / window.innerWidth) * 100);
  const y = Math.round((event.clientY / window.innerHeight) * 100);
  root.style.setProperty("--cursor-x", `${x}%`);
  root.style.setProperty("--cursor-y", `${y}%`);
};

window.addEventListener("scroll", revealOnScroll);
window.addEventListener("resize", revealOnScroll);
window.addEventListener("load", revealOnScroll);

if (!prefersReducedMotion) {
  window.addEventListener("pointermove", updateCursorGlow, { passive: true });
}
