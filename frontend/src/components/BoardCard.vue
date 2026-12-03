<template>
	<button
		type="button"
		class="board-card flex w-full flex-col gap-1 rounded-field border border-outline-gray-1 bg-surface-base p-3.5 text-left shadow-card transition-[border-color,opacity] hover:border-outline-gray-3"
		:class="lifted && 'opacity-35'"
	>
		<span class="flex items-start gap-3">
			<span class="min-w-0 flex-1 truncate text-base font-semibold text-ink-gray-9">{{
				row.title
			}}</span>
			<span
				v-if="isDeal"
				class="shrink-0 text-base font-semibold tabular-nums"
				:class="row.deal_value ? 'text-ink-gray-9' : 'text-ink-gray-5'"
				>{{ row.deal_value ? money(row.deal_value, row.currency) : "—" }}</span
			>
		</span>
		<span class="min-h-5 truncate text-sm text-ink-gray-6">{{ second || "\u00a0" }}</span>
		<!-- the same lines on every card, so cards line up: owner and badge, then phone or closing
		     date (a list of one's own has no owner: the phone takes its place) -->
		<span class="flex min-h-6 items-center gap-2 pt-2">
			<span v-if="showOwner" class="flex min-w-0 flex-1 items-center gap-1.5">
				<InitialsAvatar :name="row.owner_name || '?'" size="xs" />
				<span class="truncate text-sm text-ink-gray-7">{{
					firstName(row.owner_name) || "Unassigned"
				}}</span>
			</span>
			<span v-else class="flex min-w-0 flex-1"><ContactLine /></span>
			<StatusBadge v-if="badge" :badge="badge" class="shrink-0" />
		</span>
		<span v-if="showOwner" class="flex min-h-5 min-w-0"><ContactLine /></span>
	</button>
</template>

<script setup>
// A deal or lead on the Pipeline board. A deal: name and value, its contact, then its owner (on a team
// list), how it's doing and when it should close. A lead: name, company, owner and phone.
// The board (PipelineBoard) handles tapping and dragging it.
import dayjs from "dayjs";
import { computed, h } from "vue";
import LucideCalendarClock from "~icons/lucide/calendar-clock";
import LucidePhone from "~icons/lucide/phone";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import StatusBadge from "@/components/StatusBadge.vue";
import { firstName, money } from "@/utils/format";

const props = defineProps({
	row: { type: Object, required: true },
	badge: { type: Object, default: null },
	// on a region, team or queue list: who has it
	showOwner: { type: Boolean, default: false },
	// being dragged: the card stays in place, faded, while its copy follows the finger
	lifted: { type: Boolean, default: false },
});

const isDeal = computed(() => props.row.doctype !== "CRM Lead");

const second = computed(() => {
	const row = props.row;
	const other = isDeal.value ? row.lead_name : row.organization;
	const parts = [other && other !== row.title ? other : ""];
	if (props.showOwner) parts.push(row.territory);
	return parts.filter(Boolean).join(" · ") || (isDeal.value ? "No contact yet" : "Lead");
});

const closingLate = computed(
	() =>
		props.row.expected_closure_date &&
		dayjs(props.row.expected_closure_date).isBefore(dayjs(), "day")
);
const closingText = computed(() =>
	props.row.expected_closure_date
		? dayjs(props.row.expected_closure_date).format("D MMM")
		: "No date"
);

// the card's last line: a deal's closing date, a lead's phone; "No phone" when it has none, so every
// card keeps the same lines
function ContactLine() {
	const deal = isDeal.value;
	const text = deal ? closingText.value : props.row.mobile_no || "No phone";
	const tone = deal
		? closingLate.value
			? "text-danger"
			: "text-ink-gray-6"
		: props.row.mobile_no
		? "text-ink-gray-6"
		: "text-ink-gray-5";
	return h(
		"span",
		{
			class: ["flex min-w-0 items-center gap-1 text-sm tabular-nums", tone],
			title: deal && !props.row.expected_closure_date ? "No closing date yet" : undefined,
		},
		[
			h(deal ? LucideCalendarClock : LucidePhone, {
				class: "size-3.5 shrink-0",
				"aria-hidden": "true",
			}),
			h("span", { class: "truncate" }, text),
		]
	);
}
</script>

<style scoped>
/* a long press lifts the card to drag it: no text selection or phone callout menu on the way */
.board-card {
	-webkit-user-select: none;
	user-select: none;
	-webkit-touch-callout: none;
}
</style>
