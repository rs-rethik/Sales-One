<template>
	<BottomSheet v-model="open" title="Deal preview" subtitle="Not saved yet" wide>
		<div class="bg-surface-gray-2 p-3 lg:p-5">
			<RecordPaper :page="page" />
		</div>
		<template #footer>
			<footer class="flex shrink-0 flex-col gap-2 border-t border-outline-gray-1 px-4 py-3">
				<p v-if="error" role="alert" class="text-center text-sm text-ink-red-7">
					{{ error }}
				</p>
				<div class="grid grid-cols-[2fr_3fr_3fr] gap-2 lg:w-[26rem] lg:self-end">
					<Button
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						@click="open = false"
					>
						Edit
					</Button>
					<Button
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						:loading="saving === 'quote'"
						@click="emit('save', 'quote')"
					>
						Save &amp; quote
					</Button>
					<Button
						variant="solid"
						size="lg"
						class="btn-lg"
						:disabled="Boolean(saving)"
						:loading="saving === 'deal'"
						@click="emit('save', 'deal')"
					>
						Save deal
					</Button>
				</div>
			</footer>
		</template>
	</BottomSheet>
</template>

<script setup>
// The New deal form as a clean page, to check before saving. Drawn from the form: nothing is saved.
import { Button } from "frappe-ui";
import { computed } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import RecordPaper from "@/components/RecordPaper.vue";
import { boot } from "@/boot";
import { longDate } from "@/utils/format";
import { lineAmount, supply, unitLabel } from "@/utils/quickDeal";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	deal: { type: Object, required: true },
	saving: { type: String, default: "" },
	error: { type: String, default: "" },
});
const emit = defineEmits(["save"]);

const page = computed(() => {
	const deal = props.deal;
	return {
		kind: "Deal",
		parties: [
			{ label: "Customer", name: deal.customer, line: deal.customerLine },
			{ label: "Contact", name: deal.contact, line: deal.contactLine },
		],
		lines: deal.lines.map((line) => ({
			name: line.fabric,
			note: [
				line.colour,
				line.width && `Dia ${line.width}`,
				supply(line).kind === "mto" && "Made to order",
			]
				.filter(Boolean)
				.join(" · "),
			qty: line.qty,
			uom: unitLabel(line.uom),
			rate: line.rate,
			amount: lineAmount(line),
		})),
		total: deal.value,
		totalQty: deal.totalQty,
		facts: [
			["Source", deal.source],
			["Expected closing", deal.closing && longDate(deal.closing)],
			["Next action", `${deal.nextAction} · ${longDate(deal.dueDate)}`],
			["Prepared by", boot.full_name],
		],
		remarks: deal.remarks,
	};
});
</script>
