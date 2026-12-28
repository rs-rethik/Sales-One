<template>
	<section class="panel flex flex-col overflow-hidden" aria-label="Print">
		<div class="flex flex-wrap items-center gap-2 px-4 py-3">
			<h2 class="mr-auto text-base font-semibold text-ink-gray-9">Print preview</h2>
			<p v-if="print.blocked" class="w-full text-sm text-ink-gray-6">{{ print.blocked }}</p>
			<template v-else>
				<Button :link="pdfUrl">
					<template #prefix><LucideDownload class="size-4" /></template>
					PDF
				</Button>
				<Button v-if="open" variant="solid" :disabled="!ready" @click="printNow">
					<template #prefix><LucidePrinter class="size-4" /></template>
					Print
				</Button>
				<Button v-else variant="solid" @click="open = true">
					<template #prefix><LucideEye class="size-4" /></template>
					Preview
				</Button>
			</template>
		</div>

		<div v-if="!print.blocked && open" class="flex flex-col">
			<div v-if="print.formats.length > 1" class="px-4 pb-3">
				<SelectField v-model="format" label="Print format" :options="formats" />
			</div>
			<div
				ref="box"
				class="relative overflow-hidden border-t border-outline-gray-1 bg-surface-gray-2"
				:style="{ height: failed ? undefined : `${height * scale}px` }"
			>
				<p v-if="failed" class="p-4 text-sm text-ink-gray-8" role="alert">
					This format couldn't be shown. Pick another one, or open it in ERPNext.
				</p>
				<div v-else-if="!ready" class="skeleton absolute inset-4" aria-busy="true" />
				<!-- Frappe's own print page, so what is shown is what is printed. It is laid out at
				     the paper's width and scaled down to fit. -->
				<iframe
					v-show="!failed"
					ref="frame"
					:key="url"
					:src="url"
					:title="`${name} as printed`"
					class="origin-top-left border-0"
					:class="!ready && 'invisible'"
					:style="{
						width: `${PAPER_WIDTH}px`,
						height: `${height}px`,
						transform: `scale(${scale})`,
					}"
					@load="onLoad"
				/>
			</div>
		</div>
	</section>
</template>

<script setup>
// A quotation or sales order as it prints: pick the print format, look at it, print it or take the PDF.
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import SelectField from "@/components/SelectField.vue";
import { isDesktop } from "@/desktop";

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	// {formats, letterhead, blocked} from documents.printing
	print: { type: Object, required: true },
});

// an A4 page (8.27in) and the grey margin the print page puts around it
const PAPER_WIDTH = 860;

// a phone shows the preview when asked: it is long, and is loaded only then
const open = ref(isDesktop.value);
const format = ref(props.print.formats[0]);
const formats = computed(() => props.print.formats.map((name) => ({ value: name, label: name })));
const query = computed(() =>
	new URLSearchParams({
		doctype: props.doctype,
		name: props.name,
		format: format.value,
		no_letterhead: props.print.letterhead ? "0" : "1",
	}).toString()
);
const url = computed(() => `/printview?${query.value}`);
const pdfUrl = computed(() => `/api/method/frappe.utils.print_format.download_pdf?${query.value}`);

const box = ref(null);
const frame = ref(null);
const ready = ref(false);
const failed = ref(false);
const height = ref(500);
const width = ref(PAPER_WIDTH);
const scale = computed(() => Math.min(1, width.value / PAPER_WIDTH));

const observer = new ResizeObserver(([entry]) => (width.value = entry.contentRect.width));
watch(box, (element, before) => {
	if (before) observer.unobserve(before);
	if (element) observer.observe(element);
});
onBeforeUnmount(() => observer.disconnect());

watch(url, () => {
	ready.value = false;
	failed.value = false;
	height.value = 500;
});

function onLoad() {
	const page = frame.value?.contentDocument;
	// an error page has no printed sheet in it
	const sheet = page?.querySelector(".print-format");
	failed.value = !sheet || !sheet.textContent.trim();
	if (failed.value) return;
	const style = page.createElement("style");
	// the page's own Print and PDF links are in the header above
	style.textContent =
		"@media screen { .action-banner { display: none } body { overflow: hidden } }";
	page.head.append(style);
	ready.value = true;
	height.value = page.documentElement.scrollHeight;
}

function printNow() {
	frame.value.contentWindow.focus();
	frame.value.contentWindow.print();
}
</script>
