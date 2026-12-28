// The laptop layout (1024px and wider): a top bar with the app's sections and a chat docked on the
// right. Phones and tablets keep the tab bar and the icon rail.
import { reactive, ref, watch } from "vue";

const laptop = window.matchMedia("(min-width: 1024px)");
export const isDesktop = ref(laptop.matches);
laptop.addEventListener("change", (event) => (isDesktop.value = event.matches));

const KEY = "sales_one_chat_dock";
// room for a third column in the inbox
const wide = window.matchMedia("(min-width: 1280px)");
export const isWide = ref(wide.matches);
wide.addEventListener("change", (event) => (isWide.value = event.matches));

// the docked chat: open or folded to a rail, and the chat it shows ("" is the list). Folded at first
// on a small laptop, then as the user left it.
export const dock = reactive({
	open: wide.matches ? localStorage.getItem(KEY) !== "0" : localStorage.getItem(KEY) === "1",
	chat: "",
});
watch(
	() => dock.open,
	(open) => localStorage.setItem(KEY, open ? "1" : "0")
);
