<template>
	<BottomSheet v-model="open" :title="invoice" :subtitle="subtitle" wide>
		<div class="flex flex-col gap-4 px-5 pb-5 pt-1">
			<SkeletonRows v-if="loading" :avatar="false" :rows="3" />
			<div v-else-if="error" class="flex flex-col items-start gap-3">
				<p role="alert" class="text-base text-ink-gray-8">{{ error }}</p>
				<Button @click="load">Try again</Button>
			</div>
			<template v-else-if="data">
				<StatusBadge :badge="docBadge(data)" class="self-start" />
				<p v-if="data.kind === 'price'" class="text-base text-ink-gray-7">
					This one corrects only the price. No goods moved.
				</p>
				<section
					v-for="item in data.items"
					:key="`${item.item_code}:${item.uom}`"
					class="rounded-field border border-outline-gray-2"
				>
					<div class="flex items-start gap-3 px-4 py-3">
						<ItemText :item="item" class="flex-1" />
						<span
							class="shrink-0 text-base font-semibold tabular-nums text-ink-gray-9"
							>{{ quantity(item.qty, item.uom) }}</span
						>
					</div>
					<ul>
						<li
							v-for="(place, index) in item.places"
							:key="index"
							class="flex items-start gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-sm"
						>
							<span class="flex min-w-0 flex-1 flex-col [overflow-wrap:anywhere]">
								<span v-if="place.batch_no" class="text-ink-gray-9"
									>Batch {{ place.batch_no }}</span
								>
								<span v-if="place.warehouse" class="text-ink-gray-6">{{
									place.warehouse
								}}</span>
							</span>
							<span class="shrink-0 text-right tabular-nums text-ink-gray-7">
								<template v-if="item.places.length > 1">{{
									quantity(place.qty, item.uom)
								}}</template>
								<span v-if="place.rolls" class="block"
									>{{ place.rolls }}
									{{ place.rolls === 1 ? "roll" : "rolls" }}</span
								>
							</span>
						</li>
					</ul>
				</section>
				<dl v-if="transport.length" class="flex flex-col gap-1 text-sm">
					<div v-for="[label, value] in transport" :key="label" class="flex gap-3">
						<dt class="w-32 shrink-0 text-ink-gray-6">{{ label }}</dt>
						<dd class="min-w-0 text-ink-gray-9 [overflow-wrap:anywhere]">
							{{ value }}
						</dd>
					</div>
				</dl>
				<p v-if="data.other_lines" class="text-sm text-ink-gray-6">
					This invoice also has {{ data.other_lines }}
					{{ data.other_lines === 1 ? "line" : "lines" }} that
					{{ data.other_lines === 1 ? "isn't" : "aren't" }} from this order.
				</p>
			</template>
		</div>
	</BottomSheet>
</template>

<script setup>
// What one Sales Invoice delivered of a Sales Order: items, quantities, batches, warehouses and transport.
// No prices (sales_one/order_invoices.py).
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref, watch } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import ItemText from "@/components/ItemText.vue";
import SkeletonRows from "@/components/SkeletonRows.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { errorText, get } from "@/utils/api";
import { docBadge, invoiceKind } from "@/utils/documents";
import { quantity } from "@/utils/format";

const open = defineModel({ type: Boolean, default: false });
const props = defineProps({
	order: { type: String, required: true },
	invoice: { type: String, default: "" },
});
const data = ref(null);
const loading = ref(false);
const error = ref("");

const day = (date) => dayjs(date).format("D MMM YYYY");
const subtitle = computed(() =>
	data.value ? `${invoiceKind(data.value)} · ${day(data.value.posting_date)}` : ""
);
const transport = computed(() =>
	[
		["Transporter", data.value.transporter_name],
		["Vehicle", data.value.vehicle_no],
		["LR number", data.value.lr_no],
		// ERPNext fills the date in even when nothing was sent by transport
		["LR date", data.value.lr_no && data.value.lr_date && day(data.value.lr_date)],
	].filter(([, value]) => value)
);

async function load() {
	const name = props.invoice;
	data.value = null;
	loading.value = true;
	error.value = "";
	try {
		const found = await get("sales_one.api.create.get_order_invoice", {
			order: props.order,
			name,
		});
		// another invoice was opened while this one loaded
		if (name === props.invoice) data.value = found;
	} catch (e) {
		if (name === props.invoice) error.value = errorText(e, "This invoice couldn't be loaded.");
	} finally {
		if (name === props.invoice) loading.value = false;
	}
}

watch(open, (value) => value && load());
</script>
