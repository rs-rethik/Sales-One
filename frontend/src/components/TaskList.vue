<template>
	<ul v-if="rows.length" class="flex flex-col">
		<li
			v-for="row in rows"
			:key="row.name"
			class="flex items-center gap-3 border-t border-outline-gray-1 px-3.5 py-2.5 first:border-t-0"
		>
			<LucideCircleCheck
				v-if="row.status === 'Done'"
				class="size-6 shrink-0 text-ink-green-7"
				aria-label="Done"
			/>
			<button
				v-else
				type="button"
				class="tap grid size-6 shrink-0 place-items-center rounded-full border-2 text-transparent transition-colors hover:border-brand hover:text-brand disabled:opacity-50"
				:class="
					row.overdue ? 'border-[color:var(--ink-amber-8)]' : 'border-outline-gray-3'
				"
				:aria-label="`Mark ${row.title} done`"
				:disabled="busy === row.name"
				@click="emit('done', row)"
			>
				<LucideCheck class="size-3.5" />
			</button>
			<button
				type="button"
				class="flex min-w-0 flex-1 flex-col gap-0.5 text-left"
				:disabled="!row.reference_docname"
				@click="emit('open', row)"
			>
				<span class="line-clamp-2 text-sm font-semibold leading-snug text-ink-gray-9">{{
					row.title
				}}</span>
				<span
					class="line-clamp-2 text-[13px] leading-snug"
					:class="row.overdue ? 'text-ink-red-7' : 'text-ink-gray-6'"
					>{{ [dueLine(row), row.reference_title].filter(Boolean).join(" · ") }}</span
				>
			</button>
			<template v-if="row.mobile_no">
				<a
					:href="`tel:${row.mobile_no}`"
					class="tap grid size-8 shrink-0 place-items-center rounded-full bg-brand-soft text-brand-ink"
					:aria-label="`Call ${row.reference_title || row.mobile_no}`"
				>
					<LucidePhone class="size-4" />
				</a>
				<button
					v-if="boot.has_inbox"
					type="button"
					class="tap grid size-8 shrink-0 place-items-center rounded-full bg-surface-gray-2 text-ink-gray-7 hover:bg-surface-gray-3"
					:aria-label="`WhatsApp ${row.reference_title || row.mobile_no}`"
					@click="emit('message', row)"
				>
					<LucideMessageCircle class="size-4" />
				</button>
			</template>
		</li>
	</ul>
	<div v-else class="flex items-center gap-3 px-4 py-4 text-base text-ink-gray-6">
		<LucideCircleCheck class="size-5 text-ink-green-7" />
		{{ emptyText }}
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { boot } from "@/boot";
import { dueText, shortDate } from "@/utils/format";

const props = defineProps({
	rows: { type: Array, required: true },
	now: { type: Object, required: true },
	busy: { type: [String, Number], default: null },
	emptyText: { type: String, default: "Nothing due. You're all caught up." },
});
const emit = defineEmits(["done", "open", "message"]);

// "Overdue since yesterday", "Overdue 3 days", "Today, 11:30 AM", "Fri 2 Jan, 10:00 AM"
function dueLine(row) {
	if (row.status === "Done") return `Done ${shortDate(row.modified)}`;
	if (!row.due_date) return "No date";
	const due = dayjs(row.due_date);
	const days = props.now.startOf("day").diff(due.startOf("day"), "day");
	if (days === 1) return "Overdue since yesterday";
	if (days > 1) return `Overdue ${days} days`;
	return `${dueText(due, props.now)}, ${due.format("h:mm A")}`;
}
</script>
