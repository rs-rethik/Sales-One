<template>
	<ul class="flex flex-col">
		<li
			v-for="row in rows"
			:key="`${row.doctype}-${row.name}`"
			class="border-t border-outline-gray-1 first:border-t-0"
		>
			<button
				type="button"
				class="flex w-full items-center gap-3 px-4 py-3 text-left hover:bg-surface-gray-1 active:bg-surface-gray-2"
				@click="emit('open', { doctype: row.doctype, name: row.name })"
			>
				<InitialsAvatar :name="row.title" />
				<div class="flex min-w-0 flex-1 flex-col gap-0.5">
					<p class="truncate text-base font-medium text-ink-gray-9">{{ row.title }}</p>
					<p class="truncate text-sm text-ink-gray-6">
						{{ row.doctype === "CRM Deal" ? "Deal" : "Lead" }} · {{ row.status }}
						<template v-if="row.deal_value">
							· {{ money(row.deal_value, row.currency || currency) }}</template
						>
					</p>
				</div>
				<span class="shrink-0 rounded-full px-2 py-0.5 text-xs font-medium" :class="tone">
					{{ label(row) }}
				</span>
			</button>
		</li>
	</ul>
</template>

<script setup>
import dayjs from "dayjs";
import { computed } from "vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import { money } from "@/utils/format";

// kind: "new" (new leads waiting), "past" (deals past their closing date), "idle" (no action)
const props = defineProps({
	rows: { type: Array, required: true },
	kind: { type: String, required: true },
	currency: { type: String, default: "INR" },
});
const emit = defineEmits(["open"]);

const tone = computed(
	() =>
		({
			new: "bg-surface-amber-2 text-ink-amber-8",
			past: "bg-surface-red-2 text-ink-red-8",
		}[props.kind] || "bg-surface-gray-2 text-ink-gray-7")
);

function label(row) {
	if (props.kind === "new") {
		const days = dayjs().startOf("day").diff(dayjs(row.creation).startOf("day"), "day");
		return days < 1
			? "Came in today"
			: days === 1
			? "Came in yesterday"
			: `Waiting ${days} days`;
	}
	if (props.kind === "past")
		return `Closing was ${dayjs(row.expected_closure_date).format("D MMM")}`;
	return `${row.idle_days} days, no action`;
}
</script>
