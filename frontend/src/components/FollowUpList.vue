<template>
	<ul v-if="rows.length" class="flex flex-col">
		<li
			v-for="row in rows"
			:key="row.name"
			class="flex items-start gap-3 border-t border-outline-gray-1 px-4 py-3 first:border-t-0"
		>
			<button
				type="button"
				class="tap group mt-0.5 grid size-6 shrink-0 place-items-center rounded-full border-2 border-outline-gray-3 text-transparent transition-colors hover:border-brand hover:text-brand disabled:opacity-50"
				:aria-label="`Mark ${row.title} done`"
				:disabled="busy === row.name"
				@click="emit('done', row)"
			>
				<LucideCheck class="size-3.5" />
			</button>
			<div class="flex min-w-0 flex-1 flex-col gap-1">
				<p class="text-base leading-snug text-ink-gray-9">{{ row.title }}</p>
				<div class="flex flex-wrap items-center gap-x-2 gap-y-1">
					<span
						class="rounded-full px-2 py-0.5 text-xs font-medium"
						:class="
							row.overdue
								? 'bg-surface-red-2 text-ink-red-8'
								: 'bg-surface-amber-2 text-ink-amber-8'
						"
					>
						{{ dueText(row.due_date, now) }}
					</span>
					<button
						v-if="row.reference_docname"
						type="button"
						class="tap truncate text-sm text-ink-gray-6 underline-offset-4 hover:text-ink-gray-9 hover:underline"
						@click="
							emit('open', {
								doctype: row.reference_doctype,
								name: row.reference_docname,
							})
						"
					>
						{{ row.reference_title || row.reference_docname }} ·
						{{ row.reference_doctype === "CRM Deal" ? "Deal" : "Lead" }}
					</button>
				</div>
			</div>
			<MoveTaskMenu
				:task="row.name"
				:title="row.title"
				:busy="busy === row.name"
				@move="(day) => emit('move', row, day)"
			/>
		</li>
	</ul>
	<div v-else class="flex items-center gap-3 px-4 pb-4 pt-1 text-base text-ink-gray-6">
		<LucideCircleCheck class="size-5 text-ink-green-7" />
		{{ emptyText }}
	</div>
</template>

<script setup>
import MoveTaskMenu from "@/components/MoveTaskMenu.vue";
import { dueText } from "@/utils/format";

defineProps({
	rows: { type: Array, required: true },
	now: { type: Object, required: true },
	busy: { type: [String, Number], default: null },
	emptyText: { type: String, default: "Nothing due. You're all caught up." },
});
const emit = defineEmits(["done", "move", "open"]);
</script>
