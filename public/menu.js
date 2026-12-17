// The shell's side menu (src/worker.ts, as on transparencia.gines.city): a drawer below 1080px,
// opened from the top bar or the bottom bar, closed with the scrim, the cross or Escape. "/" or
// Ctrl/⌘+K go to the search box.
const root = document.documentElement;
const side = document.getElementById("v2-side");
const scrim = document.querySelector(".v2-scrim");
const openers = document.querySelectorAll(".v2-menu");
const search = document.querySelector(".v2-search input");

const setOpen = (open) => {
  root.classList.toggle("v2-nav-open", open);
  openers.forEach((b) => b.setAttribute("aria-expanded", String(open)));
  if (scrim) scrim.hidden = !open;
  if (open) side?.querySelector("a[aria-current], a")?.focus({ preventScroll: true });
};

openers.forEach((b) => b.addEventListener("click", () => setOpen(!root.classList.contains("v2-nav-open"))));
document.querySelectorAll("[data-v2-close]").forEach((el) => el.addEventListener("click", () => setOpen(false)));
matchMedia("(min-width: 1080px)").addEventListener?.("change", (e) => e.matches && setOpen(false));

document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && root.classList.contains("v2-nav-open")) {
    setOpen(false);
    openers[0]?.focus();
    return;
  }
  const typing = /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName) || e.target.isContentEditable;
  if (!search || typing) return;
  if (e.key === "/" || ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k")) {
    e.preventDefault();
    search.focus();
    search.select();
  }
});
