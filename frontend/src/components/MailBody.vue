<template>
	<!-- the mail's own HTML in a frame that runs no scripts: it can't reach the app or the session -->
	<iframe
		ref="frame"
		:srcdoc="srcdoc"
		sandbox="allow-same-origin allow-popups allow-popups-to-escape-sandbox"
		referrerpolicy="no-referrer"
		class="block w-full rounded-lg bg-white"
		:style="{ height: `${height}px` }"
		title="Email message"
		@load="watch"
	/>
</template>

<script setup>
// An email's HTML body. The frame has no allow-scripts, so a mail's script never runs; same origin
// only lets the app measure the mail. Links open in a new tab.
// A mail designed wider than the screen (a 600–760 px newsletter) is laid out at its own width and
// scaled down to fit, as Gmail does, instead of squeezing its columns until words break per letter.
import { computed, onBeforeUnmount, ref } from "vue";

const props = defineProps({
	html: { type: String, default: "" },
	showQuoted: { type: Boolean, default: false },
});

const frame = ref(null);
const height = ref(80);
// smaller than this and text can't be read: the rest scrolls sideways instead
const SMALLEST = 0.45;
let watchers = [];
let width = 0;

// mail may load pictures from the web and from this site (its attachments), nothing else
const POLICY =
	"default-src 'none'; img-src 'self' https: http: data: cid:; style-src 'unsafe-inline' https:; font-src https: data:";
const STYLE = `
	html, body { margin: 0; padding: 0; background: #fff; overflow-y: hidden; }
	body { color: #1f1f1f; font: 15px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; overflow-wrap: break-word; }
	#mail { padding: 10px 12px; transform-origin: 0 0; }
	img { max-width: 100%; height: auto; }
	pre { white-space: pre-wrap; }
	a { color: #0b57d0; }
	blockquote { margin: 0 0 0 6px; padding-left: 10px; border-left: 2px solid #c4c7c5; color: #444746; }
`;
const HIDE_QUOTED =
	".gmail_quote, blockquote[type=cite], #appendonsend, #divRplyFwdMsg, #divRplyFwdMsg ~ * { display: none !important; }";

const srcdoc = computed(
	() =>
		`<!doctype html><html><head><meta charset="utf-8">` +
		`<meta http-equiv="Content-Security-Policy" content="${POLICY}">` +
		`<base target="_blank"><style>${STYLE}${props.showQuoted ? "" : HIDE_QUOTED}</style>` +
		`</head><body><div id="mail">${props.html || ""}</div></body></html>`
);

// Lay the mail out again whenever it can change size: its pictures and fonts load, the frame gets
// wider or narrower (the phone turns), or the content reflows.
function watch() {
	const doc = frame.value?.contentDocument;
	if (!doc?.body) return;
	stop();
	fit();
	const content = new ResizeObserver(() => fit());
	content.observe(doc.getElementById("mail"));
	// only a new width matters here: the frame's height is ours
	const outer = new ResizeObserver(() => frame.value?.clientWidth !== width && fit());
	outer.observe(frame.value);
	doc.addEventListener("load", fit, true);
	doc.fonts?.ready.then(fit);
	watchers = [content, outer];
}

function fit() {
	const doc = frame.value?.contentDocument;
	const mail = doc?.getElementById("mail");
	if (!mail) return;
	width = frame.value.clientWidth;
	// the mail's natural width: its widest row, or the frame when it fits
	Object.assign(mail.style, { width: "", transform: "" });
	const natural = mail.scrollWidth;
	const scale = natural > width + 1 ? Math.max(SMALLEST, width / natural) : 1;
	if (scale < 1)
		Object.assign(mail.style, { width: `${natural}px`, transform: `scale(${scale})` });
	doc.documentElement.style.overflowX = scale === SMALLEST ? "auto" : "hidden";
	height.value = Math.max(40, Math.ceil(mail.offsetHeight * scale));
}

function stop() {
	watchers.forEach((watcher) => watcher.disconnect());
	watchers = [];
}

onBeforeUnmount(stop);
</script>
