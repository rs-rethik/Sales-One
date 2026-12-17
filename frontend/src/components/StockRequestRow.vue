<template>
	<component
		:is="tappable ? 'button' : 'div'"
		:type="tappable ? 'button' : undefined"
		class="flex min-h-14 w-full items-start gap-3 border-t border-outline-gray-1 px-4 py-3 text-left"
		:class="tappable && 'hover:bg-surface-gray-1 active:bg-surface-gray-2'"
	>
		<span class="flex min-w-0 flex-1 flex-col gap-0.5">
			<span class="break-words text-base font-medium text-ink-gray-9">
				{{ row.fabric }} · {{ row.colour || "No colour" }}
			</span>
			<span class="text-sm text-ink-gray-7">
				<span class="font-semibold tabular-nums">{{
					quantity(row.quantity, row.uom)
				}}</span>
				· {{ row.customer_name || "No customer" }}
			</span>
			<span class="text-xs text-ink-gray-6">{{ detail }}</span>
		</span>
		<StatusBadge :badge="badge" />
	</component>
</template>

<script setup>
// One made-to-order request or enquiry on the user's list: what was asked, for whom, and where it is.
import dayjs from "dayjs";
import { computed } from "vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { quantity } from "@/utils/format";

const TONES = {
	Open: "amber",
	Supplied: "green",
	Lost: "red",
	Requested: "blue",
	Forwarded: "blue",
	"Planning Checked": "blue",
	"Date Confirmed": "green",
	"Sent Back": "amber",
};

const props = defineProps({
	row: { type: Object, required: true },
	tappable: { type: Boolean, default: false },
});
const day = (value) => dayjs(value).format("D MMM");
const badge = computed(() => ({
	text: props.row.status,
	tone: TONES[props.row.status] || "gray",
}));
const detail = computed(() => {
	const row = props.row;
	const parts = [day(row.requested_on || row.enquired_on)];
	if (row.delivery_date) parts.push(`delivery ${day(row.delivery_date)}`);
	else if (row.needed_by) parts.push(`needed by ${day(row.needed_by)}`);
	if (row.lost_reason) parts.push(row.lost_reason.toLowerCase());
	return parts.join(" · ");
});
</script>
