<template>
	<div class="flex flex-col gap-4">
		<!-- next step, like Pranera Connect's CRM panel -->
		<section class="panel flex flex-col gap-3 p-4">
			<div class="flex items-center gap-2">
				<h2 class="flex-1 text-sm font-semibold text-ink-gray-8">
					Next step<template v-if="record.next_task?.due_date">
						· {{ dueText(record.next_task.due_date).toLowerCase() }}</template
					>
				</h2>
				<!-- straight to a follow-up for this record: the ＋ sheet's other forms don't belong here -->
				<router-link
					:to="{ name: 'NewFollowUp', query: context }"
					class="tap flex items-center gap-1 rounded-control px-2 py-1 text-sm text-ink-gray-6 hover:bg-surface-gray-2 active:bg-surface-gray-3"
					aria-label="Add a follow-up"
				>
					<LucidePlus class="size-4" /> Add
				</router-link>
			</div>
			<template v-if="record.next_task">
				<p class="text-base text-ink-gray-9">{{ record.next_task.title }}</p>
				<div class="flex justify-end gap-2">
					<MoveTaskMenu
						:title="record.next_task.title"
						:busy="busy === 'move'"
						@move="(day) => changeTask('move_task', { due_date: day }, 'move')"
					/>
					<Button
						variant="solid"
						:loading="busy === 'done'"
						@click="changeTask('complete_task', {}, 'done')"
					>
						<template #prefix><LucideCheck class="size-4" /></template>
						Done
					</Button>
				</div>
			</template>
			<p v-else class="text-base text-ink-gray-6">
				No follow-up planned. Add one so this {{ kind.toLowerCase() }} doesn't go quiet.
			</p>
			<p
				v-if="record.next_step && record.next_step !== record.next_task?.title"
				class="text-sm text-ink-gray-6"
			>
				Noted in CRM: {{ record.next_step }}
			</p>
		</section>

		<p
			v-if="record.customer_disabled"
			role="status"
			class="flex items-start gap-3 rounded-card bg-surface-amber-1 px-4 py-3 text-base text-ink-amber-8"
		>
			<LucideClock class="mt-0.5 size-5 shrink-0" />
			<span
				>The customer {{ record.customer }} is waiting for the office to check and enable
				it in ERPNext. Quotes and orders open after that.</span
			>
		</p>

		<!-- a lead made into a deal: the deal is where the work goes on -->
		<router-link
			v-if="record.deal"
			:to="{ name: 'Deal', params: { name: record.deal } }"
			class="flex items-center gap-3 rounded-card bg-surface-green-1 px-4 py-3 text-ink-green-8 hover:opacity-90"
		>
			<LucideHandshake class="size-5 shrink-0" />
			<span class="flex-1 text-base">Converted to deal {{ record.deal }}</span>
			<LucideChevronRight class="size-4 shrink-0" />
		</router-link>
		<div
			v-else-if="canConvert && stageType === 'Won'"
			class="flex items-center gap-3 rounded-card bg-brand-soft px-4 py-3 text-brand-ink"
		>
			<span class="flex-1 text-base">
				{{ record.status }}. Make it a deal to quote and follow the order.
			</span>
			<Button
				variant="solid"
				class="shrink-0"
				:loading="converting"
				@click="emit('convert')"
			>
				Convert to deal
			</Button>
		</div>
	</div>
</template>

<script setup>
// A deal or lead's next follow-up, done or moved from here, and what stands in its way: a customer the
// office must enable, or a won lead that isn't a deal yet.
import { Button } from "frappe-ui";
import dayjs from "dayjs";
import { computed, ref } from "vue";
import MoveTaskMenu from "@/components/MoveTaskMenu.vue";
import { errorText, post } from "@/utils/api";
import { dueText } from "@/utils/format";
import { toast } from "@/utils/toast";

const props = defineProps({
	record: { type: Object, required: true },
	canConvert: { type: Boolean, default: false },
	converting: { type: Boolean, default: false },
});
const emit = defineEmits(["changed", "convert"]);

const kind = computed(() => (props.record.doctype === "CRM Deal" ? "Deal" : "Lead"));
const context = computed(() => ({
	doctype: props.record.doctype,
	name: props.record.name,
	title: props.record.title,
}));
const stageType = computed(
	() => props.record.stages.find((s) => s.name === props.record.status)?.type
);
const busy = ref("");

async function changeTask(method, values, which) {
	busy.value = which;
	try {
		await post(`sales_one.api.today.${method}`, {
			task: props.record.next_task.name,
			...values,
		});
		toast.success(
			which === "done" ? "Done" : `Moved to ${dayjs(values.due_date).format("ddd D MMM")}`
		);
		emit("changed");
	} catch (e) {
		toast.error(errorText(e, "The follow-up couldn't be changed. Try again."));
	} finally {
		busy.value = "";
	}
}
</script>
