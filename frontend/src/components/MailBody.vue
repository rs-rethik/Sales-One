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
		@load="fit"
	/>
</template>

<script setup>
// An email's HTML body. The frame has no allow-scripts, so a mail's script never runs; same origin
// only lets the app read the frame's height. Links open in a new tab.
import { computed, onBeforeUnmount, ref } from "vue";

const props = defineProps({
	html: { type: String, default: "" },
	showQuoted: { type: Boolean, default: false },
});

const frame = ref(null);
const height = ref(80);
let watcher = null;

// mail may load pictures from the web and from this site (its attachments), nothing else
const POLICY =
	"default-src 'none'; img-src 'self' https: http: data: cid:; style-src 'unsafe-inline' https:; font-src https: data:";
const STYLE = `
	html, body { margin: 0; padding: 0; background: #fff; }
	body { padding: 12px 14px; color: #1f1f1f; font: 15px/1.55 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif; overflow-wrap: anywhere; }
	img { max-width: 100%; height: auto; }
	table { max-width: 100%; }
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
		`</head><body>${props.html || ""}</body></html>`
);

// grow the frame to its content, and again as its pictures load
function fit() {
	const doc = frame.value?.contentDocument;
	if (!doc?.body) return;
	// the body's own height: the page's scrollHeight is never less than the frame, so it only grows
	const measure = () =>
		(height.value = Math.max(40, Math.ceil(doc.body.getBoundingClientRect().height)));
	measure();
	watcher?.disconnect();
	watcher = new ResizeObserver(measure);
	watcher.observe(doc.body);
}

onBeforeUnmount(() => watcher?.disconnect());
</script>
