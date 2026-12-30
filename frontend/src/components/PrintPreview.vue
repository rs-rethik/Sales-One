<template>
	<p v-if="print.blocked" class="p-5 text-base text-ink-gray-8">{{ print.blocked }}</p>
	<div v-else class="flex flex-col">
		<div
			class="sticky top-0 z-10 flex flex-wrap items-center gap-2 border-b border-outline-gray-1 bg-surface-base px-5 py-3"
		>
			<SelectField
				v-if="print.formats.length > 1"
				v-model="format"
				label="Print format"
				:options="formats"
				class="min-w-0 basis-full sm:flex-1 sm:basis-0"
			/>
			<Button :link="pdfUrl" class="ml-auto">
				<template #prefix><LucideDownload class="size-4" /></template>
				PDF
			</Button>
			<Button variant="solid" :disabled="!ready" @click="printNow">
				<template #prefix><LucidePrinter class="size-4" /></template>
				Print
			</Button>
		</div>
		<div
			ref="box"
			class="relative overflow-hidden bg-surface-gray-2"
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
</template>

<script setup>
// A quotation or sales order as it prints: pick the print format, look at it, print it or take the PDF.
// It fills the panel that Document.vue slides in, and loads only then.
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, ref, watch } from "vue";
import SelectField from "@/components/SelectField.vue";

const props = defineProps({
	doctype: { type: String, required: true },
	name: { type: String, required: true },
	// {formats, letterhead, blocked} from documents.printing
	print: { type: Object, required: true },
});

// an A4 page (8.27in) and the grey margin the print page puts around it
const PAPER_WIDTH = 860;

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
	// the page's own Print and PDF links are above it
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
