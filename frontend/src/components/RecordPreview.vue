<template>
	<BottomSheet v-model="open" :title="`${kind} preview`" :subtitle="record.name" wide>
		<div class="bg-surface-gray-2 p-3 lg:p-5">
			<RecordPaper ref="paper" :page="page" />
		</div>
		<template #footer>
			<footer
				class="flex shrink-0 justify-end gap-2 border-t border-outline-gray-1 px-4 py-3 max-sm:[&>*]:flex-1"
			>
				<Button size="lg" class="btn-lg" @click="open = false">Close</Button>
				<Button variant="solid" size="lg" class="btn-lg" @click="paper.print()">
					<template #prefix><LucidePrinter class="size-4" /></template>
					Print
				</Button>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// A saved deal or lead as a clean page to read or print, from what its page has loaded (Record.vue).
import { Button } from "frappe-ui";
import { computed, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import RecordPaper from "@/components/RecordPaper.vue";
import { longDate, quantity } from "@/utils/format";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({ record: { type: Object, required: true } });
const paper = ref(null);
const isDeal = computed(() => props.record.doctype === "CRM Deal");
const kind = computed(() => (isDeal.value ? "Deal" : "Lead"));

// the server cuts a long note at this length (record.py)
const NOTE_LIMIT = 280;
const joined = (...parts) => parts.filter(Boolean).join(" · ");

const page = computed(() => {
	const r = props.record;
	const units = new Set(r.products.map((row) => row.uom));
	const qty = r.products.reduce((sum, row) => sum + (Number(row.qty) || 0), 0);
	const note = r.timeline.find((item) => item.kind === "note" && item.title === "Remarks");
	const task = r.next_task;
	return {
		kind: kind.value,
		number: r.name,
		date: r.creation,
		parties: [
			{
				label: isDeal.value ? "Customer" : "Company",
				name: r.organization || (isDeal.value ? r.title : "–"),
				line: joined(r.territory, r.custom_gstin && `GSTIN ${r.custom_gstin}`),
			},
			{
				label: "Contact",
				name: r.lead_name || r.first_name || r.mobile_no || r.email || "–",
				// "N/A" is saved when no job title was typed (sales_one/capture.py)
				line: joined(r.job_title !== "N/A" && r.job_title, r.mobile_no, r.email),
			},
		],
		lines: r.products.map((row) => ({
			name: row.commercial_name || row.product_name || row.item_code,
			note: row.item_code,
			qty: row.qty,
			uom: row.uom,
			rate: row.rate,
			amount: row.amount,
		})),
		currency: r.currency,
		total: r.products_total,
		// one figure only when every line is in the same unit
		totalQty: units.size === 1 && qty ? quantity(qty, [...units][0]) : "",
		facts: [
			["Status", r.status],
			["Source", r.source],
			["Temperature", r.lead_temperature],
			["Expected closing", r.expected_closure_date && longDate(r.expected_closure_date)],
			["Next step", task && joined(task.title, task.due_date && longDate(task.due_date))],
			["Owner", r.owner_name],
		],
		remarks: note && note.text + (note.text.length >= NOTE_LIMIT ? "…" : ""),
	};
});
</script>
